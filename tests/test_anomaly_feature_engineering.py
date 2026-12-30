import numpy as np
import pandas as pd
import pytest

from app.ml.anomaly_detection.anomaly_feature_engineering import (
    create_daily_anomaly_features,
    create_training_baselines,
)


@pytest.fixture
def sample_readings():
    """Create two complete days of readings for two meters."""

    records = []

    for meter_id in [1, 3]:
        for day in ["2025-01-01", "2025-01-02"]:
            timestamps = pd.date_range(
                start=day,
                periods=96,
                freq="15min",
            )

            for index, timestamp in enumerate(timestamps):
                records.append(
                    {
                        "meter_id": meter_id,
                        "date": timestamp.normalize(),
                        "month": timestamp.month,
                        "hour": timestamp.hour,
                        "energy_kwh": (0.10 + timestamp.hour * 0.001 + index * 0.0001),
                    }
                )

    return pd.DataFrame(records)


@pytest.fixture
def sample_baselines(sample_readings):
    return create_training_baselines(sample_readings)


def test_create_training_baselines_success(sample_readings):
    hourly, seasonal = create_training_baselines(sample_readings)

    assert not hourly.empty
    assert not seasonal.empty

    assert set(hourly.columns) == {
        "meter_id",
        "month",
        "hour",
        "hourly_baseline_kwh",
    }

    assert set(seasonal.columns) == {
        "meter_id",
        "month",
        "seasonal_baseline_kwh",
    }

    assert set(hourly["meter_id"]) == {1, 3}
    assert set(seasonal["meter_id"]) == {1, 3}


def test_create_training_baselines_uses_median(sample_readings):
    hourly, seasonal = create_training_baselines(sample_readings)

    first_hour = sample_readings[
        (sample_readings["meter_id"] == 1) & (sample_readings["hour"] == 0)
    ]

    expected_hourly = first_hour["energy_kwh"].median()

    actual_hourly = hourly.loc[
        (hourly["meter_id"] == 1) & (hourly["hour"] == 0),
        "hourly_baseline_kwh",
    ].iloc[0]

    assert actual_hourly == pytest.approx(expected_hourly)

    daily_totals = (
        sample_readings[sample_readings["meter_id"] == 1]
        .groupby("date")["energy_kwh"]
        .sum()
    )

    expected_seasonal = daily_totals.median()

    actual_seasonal = seasonal.loc[
        seasonal["meter_id"] == 1,
        "seasonal_baseline_kwh",
    ].iloc[0]

    assert actual_seasonal == pytest.approx(expected_seasonal)


def test_create_training_baselines_empty_data():
    with pytest.raises(ValueError, match="missing required columns"):
        create_training_baselines(pd.DataFrame())


def test_create_training_baselines_missing_columns(sample_readings):
    data = sample_readings.drop(columns=["energy_kwh"])

    with pytest.raises(ValueError, match="missing required columns"):
        create_training_baselines(data)


def test_create_training_baselines_no_complete_days(sample_readings):
    incomplete_data = sample_readings.iloc[:50].copy()

    with pytest.raises(ValueError, match="Unable to calculate training baselines"):
        create_training_baselines(incomplete_data)


def test_create_training_baselines_ignores_incomplete_days(sample_readings):
    incomplete_day = sample_readings.iloc[:10].copy()
    incomplete_day["date"] = pd.Timestamp("2025-01-03")

    incomplete_day["month"] = 1
    data = pd.concat([sample_readings, incomplete_day], ignore_index=True)

    _, seasonal = create_training_baselines(data)

    assert len(seasonal) == 2


def test_create_daily_anomaly_features_success(
    sample_readings,
    sample_baselines,
):
    hourly, seasonal = sample_baselines

    result = create_daily_anomaly_features(
        sample_readings,
        hourly,
        seasonal,
    )

    expected_columns = [
        "meter_id",
        "date",
        "daily_ratio",
        "max_interval_ratio",
        "std_interval_ratio",
        "p95_interval_ratio",
        "high_interval_count",
        "total_excess_kwh",
        "max_excess_kwh",
    ]

    assert result.columns.tolist() == expected_columns
    assert len(result) == 4
    assert set(result["meter_id"]) == {1, 3}
    assert np.isfinite(result.iloc[:, 2:].to_numpy(dtype=float)).all()


def test_create_daily_anomaly_features_has_seven_features(
    sample_readings,
    sample_baselines,
):
    hourly, seasonal = sample_baselines

    result = create_daily_anomaly_features(
        sample_readings,
        hourly,
        seasonal,
    )

    feature_columns = result.columns.difference(["meter_id", "date"])

    assert len(feature_columns) == 7


def test_create_daily_anomaly_features_empty_readings():
    with pytest.raises(ValueError, match="missing required columns"):
        create_daily_anomaly_features(
            pd.DataFrame(),
            pd.DataFrame(),
            pd.DataFrame(),
        )


def test_create_daily_anomaly_features_missing_columns(
    sample_readings,
    sample_baselines,
):
    hourly, seasonal = sample_baselines
    data = sample_readings.drop(columns=["energy_kwh"])

    with pytest.raises(ValueError, match="missing required columns"):
        create_daily_anomaly_features(data, hourly, seasonal)


def test_create_daily_anomaly_features_missing_hourly_baseline(
    sample_readings,
    sample_baselines,
):
    hourly, seasonal = sample_baselines

    hourly = hourly.drop(
        hourly[(hourly["meter_id"] == 1) & (hourly["hour"] == 0)].index
    )

    with pytest.raises(ValueError, match="Missing hourly training baselines"):
        create_daily_anomaly_features(sample_readings, hourly, seasonal)


def test_create_daily_anomaly_features_missing_seasonal_baseline(
    sample_readings,
    sample_baselines,
):
    hourly, seasonal = sample_baselines
    seasonal = seasonal[seasonal["meter_id"] != 1]

    with pytest.raises(ValueError, match="Missing seasonal training baselines"):
        create_daily_anomaly_features(sample_readings, hourly, seasonal)


def test_create_daily_anomaly_features_ignores_incomplete_days(
    sample_readings,
    sample_baselines,
):
    hourly, seasonal = sample_baselines

    incomplete_day = sample_readings.iloc[:20].copy()
    incomplete_day["date"] = pd.Timestamp("2025-01-03")

    data = pd.concat([sample_readings, incomplete_day], ignore_index=True)

    result = create_daily_anomaly_features(data, hourly, seasonal)

    assert len(result) == 4
    assert pd.Timestamp("2025-01-03") not in result["date"].values


def test_create_daily_anomaly_features_no_complete_days(
    sample_readings,
    sample_baselines,
):
    hourly, seasonal = sample_baselines
    incomplete_data = sample_readings.iloc[:20].copy()

    with pytest.raises(
        ValueError,
        match="No complete daily feature records available",
    ):
        create_daily_anomaly_features(incomplete_data, hourly, seasonal)


def test_create_daily_anomaly_features_does_not_modify_original(
    sample_readings,
    sample_baselines,
):
    hourly, seasonal = sample_baselines
    original = sample_readings.copy(deep=True)

    create_daily_anomaly_features(sample_readings, hourly, seasonal)

    pd.testing.assert_frame_equal(sample_readings, original)
