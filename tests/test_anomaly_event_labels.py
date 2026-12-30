import pandas as pd
import pytest

from app.ml.anomaly_detection.anomaly_event_labels import (
    EXPECTED_READINGS,
    START_TIMESTAMP,
    create_synthetic_event_labels,
)


@pytest.fixture
def sample_readings():
    timestamps = pd.date_range(
        start=START_TIMESTAMP,
        periods=EXPECTED_READINGS,
        freq="15min",
    )

    return pd.DataFrame(
        {
            "meter_id": 1,
            "reading_timestamp": timestamps,
        }
    )


def test_create_synthetic_event_labels_success(sample_readings):
    result = create_synthetic_event_labels(sample_readings)

    assert not result.empty
    assert list(result.columns) == [
        "meter_id",
        "date",
        "synthetic_event",
    ]
    assert len(result) == 731
    assert result["meter_id"].eq(1).all()
    assert result["synthetic_event"].dtype == bool


def test_create_synthetic_event_labels_reproducible(sample_readings):
    first_result = create_synthetic_event_labels(sample_readings)
    second_result = create_synthetic_event_labels(sample_readings)

    pd.testing.assert_frame_equal(first_result, second_result)


def test_create_synthetic_event_labels_multiple_meters(sample_readings):
    second_meter = sample_readings.copy()
    second_meter["meter_id"] = 2

    data = pd.concat(
        [sample_readings, second_meter],
        ignore_index=True,
    )

    result = create_synthetic_event_labels(data)

    assert len(result) == 1462
    assert set(result["meter_id"]) == {1, 2}
    assert result.groupby("meter_id").size().to_dict() == {
        1: 731,
        2: 731,
    }


def test_create_synthetic_event_labels_empty_data():
    with pytest.raises(
        ValueError,
        match="Historical readings cannot be empty",
    ):
        create_synthetic_event_labels(pd.DataFrame())


def test_create_synthetic_event_labels_missing_columns(sample_readings):
    data = sample_readings.drop(columns=["reading_timestamp"])

    with pytest.raises(
        ValueError,
        match="Historical readings are missing required columns",
    ):
        create_synthetic_event_labels(data)


def test_create_synthetic_event_labels_duplicate_timestamps(
    sample_readings,
):
    data = pd.concat(
        [sample_readings, sample_readings.iloc[[0]]],
        ignore_index=True,
    )

    with pytest.raises(
        ValueError,
        match="Duplicate meter timestamps found",
    ):
        create_synthetic_event_labels(data)


def test_create_synthetic_event_labels_insufficient_readings(
    sample_readings,
):
    data = sample_readings.iloc[:-1].copy()

    with pytest.raises(
        ValueError,
        match=f"Meter 1 must have {EXPECTED_READINGS} historical readings",
    ):
        create_synthetic_event_labels(data)


def test_create_synthetic_event_labels_missing_interval(sample_readings):
    data = sample_readings.copy()

    data.loc[100, "reading_timestamp"] = data["reading_timestamp"].max() + pd.Timedelta(
        minutes=15
    )

    with pytest.raises(
        ValueError,
        match="Unexpected timestamps or missing intervals for meter 1",
    ):
        create_synthetic_event_labels(data)


def test_create_synthetic_event_labels_input_unchanged(sample_readings):
    original = sample_readings.copy(deep=True)

    create_synthetic_event_labels(sample_readings)

    pd.testing.assert_frame_equal(sample_readings, original)


def test_create_synthetic_event_labels_events_only_in_event_months(
    sample_readings,
):
    result = create_synthetic_event_labels(sample_readings)

    event_dates = result.loc[
        result["synthetic_event"],
        "date",
    ]

    assert event_dates.dt.month.isin([3, 4, 5, 6]).all()


def test_create_synthetic_event_labels_events_only_in_event_hours(
    sample_readings,
):
    result = create_synthetic_event_labels(sample_readings)

    event_dates = result.loc[
        result["synthetic_event"],
        "date",
    ]

    assert event_dates.dt.month.isin([3, 4, 5, 6]).all()
