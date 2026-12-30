import pandas as pd
import pytest

from app.ml.anomaly_detection.anomaly_data_split import split_anomaly_data


@pytest.fixture
def sample_data():
    return pd.DataFrame(
        {
            "meter_id": [1, 1, 3, 3, 1, 3],
            "reading_timestamp": [
                "2025-12-31 23:45:00",
                "2026-01-01 00:00:00",
                "2025-12-31 23:30:00",
                "2026-01-01 00:15:00",
                "2025-12-30 12:00:00",
                "2026-01-02 12:00:00",
            ],
            "date": pd.to_datetime(
                [
                    "2025-12-31",
                    "2026-01-01",
                    "2025-12-31",
                    "2026-01-01",
                    "2025-12-30",
                    "2026-01-02",
                ]
            ),
            "month": [12, 1, 12, 1, 12, 1],
            "hour": [23, 0, 23, 0, 12, 12],
            "energy_kwh": [0.10, 0.12, 0.15, 0.18, 0.11, 0.20],
        }
    )


def test_split_anomaly_data_success(sample_data):
    training, testing = split_anomaly_data(sample_data)

    assert len(training) == 3
    assert len(testing) == 3

    assert (training["reading_timestamp"] < pd.Timestamp("2026-01-01")).all()
    assert (testing["reading_timestamp"] >= pd.Timestamp("2026-01-01")).all()


def test_split_anomaly_data_uses_custom_cutoff(sample_data):
    training, testing = split_anomaly_data(
        sample_data,
        test_start_date="2025-12-31",
    )

    assert len(training) == 1
    assert len(testing) == 5


def test_split_anomaly_data_keeps_all_meters(sample_data):
    training, testing = split_anomaly_data(sample_data)

    assert set(training["meter_id"]) == {1, 3}
    assert set(testing["meter_id"]) == {1, 3}


def test_split_anomaly_data_is_chronological(sample_data):
    training, testing = split_anomaly_data(sample_data)

    assert training["reading_timestamp"].max() < (testing["reading_timestamp"].min())


def test_split_anomaly_data_does_not_modify_original(sample_data):
    original = sample_data.copy(deep=True)

    split_anomaly_data(sample_data)

    pd.testing.assert_frame_equal(sample_data, original)


def test_split_anomaly_data_empty_input():
    with pytest.raises(ValueError, match="missing required columns"):
        split_anomaly_data(pd.DataFrame())


def test_split_anomaly_data_missing_columns(sample_data):
    data = sample_data.drop(columns=["energy_kwh"])

    with pytest.raises(ValueError, match="missing required columns"):
        split_anomaly_data(data)


def test_split_anomaly_data_empty_training(sample_data):
    with pytest.raises(ValueError, match="Training or testing dataset is empty"):
        split_anomaly_data(
            sample_data,
            test_start_date="2025-12-30",
        )


def test_split_anomaly_data_empty_testing(sample_data):
    with pytest.raises(ValueError, match="Training or testing dataset is empty"):
        split_anomaly_data(
            sample_data,
            test_start_date="2026-01-03",
        )


def test_split_anomaly_data_invalid_timestamp(sample_data):
    sample_data.loc[0, "reading_timestamp"] = "invalid-date"

    with pytest.raises(ValueError):
        split_anomaly_data(sample_data)


def test_split_anomaly_data_invalid_cutoff(sample_data):
    with pytest.raises(ValueError):
        split_anomaly_data(
            sample_data,
            test_start_date="invalid-date",
        )
