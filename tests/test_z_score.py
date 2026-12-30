import numpy as np
import pandas as pd
import pytest

from app.ml.anomaly_detection.z_score import detect_anomalies_z_score


@pytest.fixture
def sample_data():
    return pd.DataFrame(
        {
            "meter_id": [1] * 5 + [2] * 5,
            "date": pd.date_range("2026-01-01", periods=5).tolist() * 2,
            "daily_consumption_kwh": [
                10,
                11,
                10,
                9,
                100,
                20,
                21,
                20,
                19,
                200,
            ],
        }
    )


def test_detect_anomalies_z_score_returns_expected_columns(sample_data):
    result = detect_anomalies_z_score(sample_data)

    expected_columns = {
        "consumption_mean_kwh",
        "consumption_std_kwh",
        "z_score",
        "is_anomaly",
        "anomaly_type",
    }

    assert expected_columns.issubset(result.columns)


def test_detect_anomalies_z_score_detects_high_anomaly():
    data = pd.DataFrame(
        {
            "meter_id": [1] * 11,
            "date": pd.date_range("2026-01-01", periods=11),
            "daily_consumption_kwh": [10] * 10 + [100],
        }
    )

    result = detect_anomalies_z_score(data)

    high_anomalies = result[result["anomaly_type"] == "high"]

    assert len(high_anomalies) == 1
    assert high_anomalies["z_score"].iloc[0] > 3.0


def test_detect_anomalies_z_score_detects_low_anomaly():
    data = pd.DataFrame(
        {
            "meter_id": [1] * 11,
            "date": pd.date_range("2026-01-01", periods=11),
            "daily_consumption_kwh": [100] * 10 + [0],
        }
    )

    result = detect_anomalies_z_score(data)

    low_anomalies = result[result["anomaly_type"] == "low"]

    assert len(low_anomalies) == 1
    assert low_anomalies["z_score"].iloc[0] < -3.0


def test_detect_anomalies_z_score_normal_records(sample_data):
    result = detect_anomalies_z_score(sample_data)

    normal_records = result[result["anomaly_type"] == "normal"]

    assert not normal_records.empty
    assert not normal_records["is_anomaly"].any()


def test_detect_anomalies_z_score_separate_meter_calculations(sample_data):
    result = detect_anomalies_z_score(sample_data)

    meter_one_mean = result.loc[result["meter_id"] == 1, "consumption_mean_kwh"].iloc[0]

    meter_two_mean = result.loc[result["meter_id"] == 2, "consumption_mean_kwh"].iloc[0]

    assert meter_one_mean == pytest.approx(28.0)
    assert meter_two_mean == pytest.approx(56.0)


def test_detect_anomalies_z_score_custom_threshold():
    data = pd.DataFrame(
        {
            "meter_id": [1] * 11,
            "date": pd.date_range("2026-01-01", periods=11),
            "daily_consumption_kwh": [10] * 10 + [100],
        }
    )

    result = detect_anomalies_z_score(data, threshold=2.0)

    assert result["is_anomaly"].any()


def test_detect_anomalies_z_score_zero_threshold():
    data = pd.DataFrame(
        {
            "meter_id": [1, 1, 1],
            "date": pd.date_range("2026-01-01", periods=3),
            "daily_consumption_kwh": [10, 20, 30],
        }
    )

    with pytest.raises(
        ValueError,
        match="Threshold must be a positive finite number",
    ):
        detect_anomalies_z_score(data, threshold=0)


@pytest.mark.parametrize("threshold", [-1, -3.5])
def test_detect_anomalies_z_score_negative_threshold(sample_data, threshold):
    with pytest.raises(
        ValueError,
        match="Threshold must be a positive finite number",
    ):
        detect_anomalies_z_score(sample_data, threshold=threshold)


@pytest.mark.parametrize("threshold", [float("inf"), float("-inf"), float("nan")])
def test_detect_anomalies_z_score_non_finite_threshold(sample_data, threshold):
    with pytest.raises(
        ValueError,
        match="Threshold must be a positive finite number",
    ):
        detect_anomalies_z_score(sample_data, threshold=threshold)


@pytest.mark.parametrize("threshold", [True, False])
def test_detect_anomalies_z_score_boolean_threshold(sample_data, threshold):
    with pytest.raises(
        ValueError,
        match="Threshold must be a positive finite number",
    ):
        detect_anomalies_z_score(sample_data, threshold=threshold)


@pytest.mark.parametrize("threshold", ["3", None, [], {}])
def test_detect_anomalies_z_score_invalid_threshold_type(sample_data, threshold):
    with pytest.raises(
        ValueError,
        match="Threshold must be a positive finite number",
    ):
        detect_anomalies_z_score(sample_data, threshold=threshold)


@pytest.mark.parametrize(
    "missing_column",
    ["meter_id", "date", "daily_consumption_kwh"],
)
def test_detect_anomalies_z_score_missing_columns(sample_data, missing_column):
    data = sample_data.drop(columns=[missing_column])

    with pytest.raises(
        ValueError,
        match=f"Missing required columns: {missing_column}",
    ):
        detect_anomalies_z_score(data)


def test_detect_anomalies_z_score_zero_standard_deviation():
    data = pd.DataFrame(
        {
            "meter_id": [1, 1, 1],
            "date": pd.date_range("2026-01-01", periods=3),
            "daily_consumption_kwh": [10, 10, 10],
        }
    )

    result = detect_anomalies_z_score(data)

    assert (result["consumption_std_kwh"] == 0).all()
    assert (result["z_score"] == 0).all()
    assert not result["is_anomaly"].any()


def test_detect_anomalies_z_score_input_unchanged(sample_data):
    original = sample_data.copy(deep=True)

    detect_anomalies_z_score(sample_data)

    pd.testing.assert_frame_equal(sample_data, original)


def test_detect_anomalies_z_score_finite_scores(sample_data):
    result = detect_anomalies_z_score(sample_data)

    assert np.isfinite(result["z_score"]).all()
