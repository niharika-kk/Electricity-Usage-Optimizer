from datetime import date
from unittest.mock import MagicMock

import pandas as pd
import pytest

from app.ml.etl.etl_pipeline import (
    extract_data,
    load_daily_data,
    load_monthly_data,
    transform_data,
)


@pytest.fixture
def complete_readings():
    """Create one complete day of synthetic 15-minute meter readings."""

    timestamps = pd.date_range(
        start="2025-01-01 00:00:00",
        periods=96,
        freq="15min",
    )

    return pd.DataFrame(
        {
            "meter_id": [1] * 96,
            "reading_timestamp": timestamps,
            "energy_kwh": [0.1] * 96,
            "reading_source": ["historical"] * 96,
            "avg_voltage": [230.0] * 96,
            "avg_current": [5.0] * 96,
            "frequency_hz": [50.0] * 96,
        }
    )


def test_extract_data_returns_dataframe():
    db = MagicMock()

    records = [
        {
            "meter_id": 1,
            "reading_timestamp": pd.Timestamp("2025-01-01 00:00"),
            "energy_kwh": 0.1,
            "reading_source": "historical",
            "avg_voltage": 230.0,
            "avg_current": 5.0,
            "frequency_hz": 50.0,
        }
    ]

    db.execute.return_value.mappings.return_value.all.return_value = records

    result = extract_data(db)

    assert isinstance(result, pd.DataFrame)
    assert len(result) == 1
    assert result.loc[0, "meter_id"] == 1
    assert result.loc[0, "reading_source"] == "historical"
    db.execute.assert_called_once()


def test_extract_data_returns_empty_dataframe():
    db = MagicMock()
    db.execute.return_value.mappings.return_value.all.return_value = []

    result = extract_data(db)

    assert isinstance(result, pd.DataFrame)
    assert result.empty
    db.execute.assert_called_once()


def test_transform_data_success(complete_readings):
    result = transform_data(complete_readings)

    assert len(result) == 1
    assert result.loc[0, "meter_id"] == 1
    assert result.loc[0, "date"] == date(2025, 1, 1)
    assert result.loc[0, "daily_consumption_kwh"] == 9.6
    assert result.loc[0, "day"] == 1
    assert result.loc[0, "month"] == 1
    assert result.loc[0, "year"] == 2025
    assert result.loc[0, "day_of_week"] == 2
    assert not result.loc[0, "is_weekend"]


def test_transform_data_empty():
    data = pd.DataFrame(columns=["meter_id", "reading_timestamp", "energy_kwh"])

    with pytest.raises(
        ValueError,
        match="No meter readings available",
    ):
        transform_data(data)


def test_transform_data_missing_required_values(complete_readings):
    complete_readings.loc[0, "energy_kwh"] = None

    with pytest.raises(
        ValueError,
        match="Missing values found",
    ):
        transform_data(complete_readings)


def test_transform_data_invalid_energy_values(complete_readings):
    complete_readings["energy_kwh"] = complete_readings["energy_kwh"].astype(object)

    complete_readings.loc[0, "energy_kwh"] = "invalid"

    with pytest.raises(
        ValueError,
        match="Invalid energy consumption",
    ):
        transform_data(complete_readings)


def test_transform_data_duplicate_readings(complete_readings):
    duplicate = pd.concat(
        [complete_readings, complete_readings.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(
        ValueError,
        match="duplicate readings",
    ):
        transform_data(duplicate)


def test_transform_data_negative_energy(complete_readings):
    complete_readings.loc[0, "energy_kwh"] = -1.0

    with pytest.raises(
        ValueError,
        match="Negative energy consumption",
    ):
        transform_data(complete_readings)


def test_transform_data_excludes_incomplete_day(complete_readings):
    incomplete = complete_readings.iloc[:-1].copy()

    with pytest.raises(
        ValueError,
        match="No complete daily records",
    ):
        transform_data(incomplete)


def test_transform_data_excludes_invalid_intervals(complete_readings):
    # Use a unique timestamp that breaks the 15-minute interval sequence.
    complete_readings.loc[10, "reading_timestamp"] = pd.Timestamp("2025-01-01 02:40:00")

    with pytest.raises(
        ValueError,
        match="No complete daily records",
    ):
        transform_data(complete_readings)


def test_transform_data_identifies_weekend():
    timestamps = pd.date_range(
        start="2025-01-04 00:00:00",
        periods=96,
        freq="15min",
    )

    data = pd.DataFrame(
        {
            "meter_id": [1] * 96,
            "reading_timestamp": timestamps,
            "energy_kwh": [0.2] * 96,
        }
    )

    result = transform_data(data)

    assert len(result) == 1
    assert result.loc[0, "day_of_week"] == 5
    assert result.loc[0, "is_weekend"]


def test_load_daily_data_success():
    db = MagicMock()

    data = pd.DataFrame(
        {
            "meter_id": [1],
            "date": [pd.Timestamp("2025-01-01")],
            "daily_consumption_kwh": [9.6],
        }
    )

    load_daily_data(db, data)

    db.execute.assert_called_once()

    statement = db.execute.call_args.args[0]
    assert statement.compile().params["meter_id_m0"] == 1


def test_load_daily_data_empty():
    db = MagicMock()

    data = pd.DataFrame(columns=["meter_id", "date", "daily_consumption_kwh"])

    with pytest.raises(
        ValueError,
        match="No daily records available",
    ):
        load_daily_data(db, data)

    db.execute.assert_not_called()


def test_load_monthly_data_success():
    db = MagicMock()

    data = pd.DataFrame(
        {
            "meter_id": [1],
            "month_start": [pd.Timestamp("2025-01-01")],
            "monthly_consumption_kwh": [297.6],
        }
    )

    load_monthly_data(db, data)

    db.execute.assert_called_once()

    statement = db.execute.call_args.args[0]
    assert statement.compile().params["meter_id_m0"] == 1


def test_load_monthly_data_empty():
    db = MagicMock()

    data = pd.DataFrame(
        columns=[
            "meter_id",
            "month_start",
            "monthly_consumption_kwh",
        ]
    )

    with pytest.raises(
        ValueError,
        match="No monthly records available",
    ):
        load_monthly_data(db, data)

    db.execute.assert_not_called()
