import numpy as np
import pandas as pd
import pytest

import app.ml.anomaly_detection.anomaly_preprocessing as preprocessing


@pytest.fixture
def sample_data():
    """Create sample readings for two meters."""
    return pd.DataFrame(
        {
            "meter_id": [3, 1, 3, 1],
            "reading_timestamp": [
                "2026-01-01 01:00:00",
                "2026-01-01 00:00:00",
                "2026-01-01 00:00:00",
                "2026-01-01 01:00:00",
            ],
            "energy_kwh": ["0.15", "0.10", "0.12", "0.11"],
            "avg_voltage": ["230", "231", "229", "232"],
            "avg_current": ["5", "4", "4.5", "5.2"],
            "frequency_hz": ["50", "50", "50", "50"],
        }
    )


def test_preprocess_valid_data(sample_data):
    result = preprocessing.preprocess_anomaly_data(sample_data)

    assert len(result) == 4
    assert result["meter_id"].tolist() == [1, 1, 3, 3]
    assert result["date"].notna().all()
    assert result["month"].tolist() == [1, 1, 1, 1]
    assert result["hour"].tolist() == [0, 1, 0, 1]
    assert pd.api.types.is_datetime64_any_dtype(result["reading_timestamp"])
    assert pd.api.types.is_numeric_dtype(result["energy_kwh"])


def test_preprocess_sorts_readings(sample_data):
    result = preprocessing.preprocess_anomaly_data(sample_data)

    assert result["reading_timestamp"].is_monotonic_increasing is False or (
        result["meter_id"].tolist() == [1, 1, 3, 3]
    )

    assert result.iloc[0]["reading_timestamp"] < result.iloc[1]["reading_timestamp"]


def test_preprocess_does_not_modify_original_data(sample_data):
    original = sample_data.copy(deep=True)

    preprocessing.preprocess_anomaly_data(sample_data)

    pd.testing.assert_frame_equal(sample_data, original)


def test_preprocess_empty_data():
    with pytest.raises(ValueError, match="cannot be empty"):
        preprocessing.preprocess_anomaly_data(pd.DataFrame())


def test_preprocess_missing_columns(sample_data):
    data = sample_data.drop(columns=["avg_voltage"])

    with pytest.raises(ValueError, match="Missing required columns"):
        preprocessing.preprocess_anomaly_data(data)


def test_preprocess_invalid_timestamp(sample_data):
    sample_data.loc[0, "reading_timestamp"] = "invalid-date"

    with pytest.raises(ValueError):
        preprocessing.preprocess_anomaly_data(sample_data)


def test_preprocess_invalid_numeric_value(sample_data):
    sample_data.loc[0, "energy_kwh"] = "invalid"

    with pytest.raises(ValueError):
        preprocessing.preprocess_anomaly_data(sample_data)


def test_preprocess_missing_values(sample_data):
    sample_data.loc[0, "avg_current"] = np.nan

    with pytest.raises(ValueError, match="missing values"):
        preprocessing.preprocess_anomaly_data(sample_data)


@pytest.mark.parametrize(
    "column",
    ["energy_kwh", "avg_voltage", "avg_current", "frequency_hz"],
)
def test_preprocess_non_finite_values(sample_data, column):
    sample_data[column] = sample_data[column].astype(float)
    sample_data.loc[0, column] = np.inf

    with pytest.raises(ValueError, match="finite values"):
        preprocessing.preprocess_anomaly_data(sample_data)


def test_preprocess_duplicate_readings(sample_data):
    duplicate = pd.concat(
        [sample_data, sample_data.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(ValueError, match="Duplicate meter readings"):
        preprocessing.preprocess_anomaly_data(duplicate)


def test_load_historical_readings_success(sample_data, monkeypatch):
    db = pytest.Mock() if hasattr(pytest, "Mock") else None
    from unittest.mock import MagicMock

    db = MagicMock()
    query = db.query.return_value
    query.filter.return_value = query
    query.order_by.return_value = query

    query.all.return_value = list(sample_data.itertuples(index=False, name=None))

    monkeypatch.setattr(preprocessing, "SessionLocal", lambda: db)

    result = preprocessing.load_historical_readings()

    assert len(result) == 4
    assert result["meter_id"].tolist() == [1, 1, 3, 3]
    db.close.assert_called_once()


def test_load_historical_readings_empty_database(monkeypatch):
    from unittest.mock import MagicMock

    db = MagicMock()
    query = db.query.return_value
    query.filter.return_value = query
    query.order_by.return_value = query
    query.all.return_value = []

    monkeypatch.setattr(preprocessing, "SessionLocal", lambda: db)

    with pytest.raises(ValueError, match="No historical readings found"):
        preprocessing.load_historical_readings()

    db.close.assert_called_once()
