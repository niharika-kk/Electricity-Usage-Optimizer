from datetime import date, datetime, timedelta
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import IsolationForest

from app.ml.anomaly_detection.isolation_forest import ANOMALY_FEATURES
from app.services.anomaly_service import AnomalyService


@pytest.fixture
def target_date():
    return date(2026, 10, 28)


@pytest.fixture
def meter_id():
    return 1


@pytest.fixture
def readings(meter_id, target_date):
    start = datetime.combine(target_date, datetime.min.time())

    return [
        MagicMock(
            meter_id=meter_id,
            reading_timestamp=start + timedelta(minutes=15 * index),
            energy_kwh=0.05,
        )
        for index in range(96)
    ]


@pytest.fixture
def mock_db(readings):
    db = MagicMock()
    db.query.return_value.filter.return_value.order_by.return_value.all.return_value = (
        readings
    )
    return db


@pytest.fixture
def mock_model():
    model = MagicMock(spec=IsolationForest)
    model.predict.return_value = np.array([1])
    model.decision_function.return_value = np.array([0.15])
    return model


@pytest.fixture
def models(mock_model):
    return {1: mock_model}


@pytest.fixture
def baselines():
    return {
        "hourly_baselines": pd.DataFrame(
            {
                "meter_id": [1],
                "month": [10],
                "hour": [0],
                "hourly_median_kwh": [0.05],
            }
        ),
        "seasonal_baselines": pd.DataFrame(
            {
                "meter_id": [1],
                "month": [10],
                "daily_median_kwh": [4.8],
            }
        ),
    }


@pytest.fixture
def valid_features(target_date):
    return pd.DataFrame(
        {
            "meter_id": [1],
            "date": pd.to_datetime([target_date]),
            **{feature: [0.5] for feature in ANOMALY_FEATURES},
        }
    )


def test_predict_for_day_normal_prediction(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
    valid_features,
):
    with patch(
        "app.services.anomaly_service.create_daily_anomaly_features",
        return_value=valid_features,
    ):
        result = AnomalyService.predict_for_day(
            mock_db,
            meter_id,
            target_date,
            models,
            baselines,
        )

    assert result == {
        "meter_id": 1,
        "date": "2026-10-28",
        "prediction": 1,
        "is_anomaly": False,
        "anomaly_score": 0.15,
        "status": "Normal",
    }


def test_predict_for_day_anomaly_detected(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
    valid_features,
):
    models[1].predict.return_value = np.array([-1])
    models[1].decision_function.return_value = np.array([-0.2])

    with patch(
        "app.services.anomaly_service.create_daily_anomaly_features",
        return_value=valid_features,
    ):
        result = AnomalyService.predict_for_day(
            mock_db,
            meter_id,
            target_date,
            models,
            baselines,
        )

    assert result["prediction"] == -1
    assert result["is_anomaly"] is True
    assert result["status"] == "Anomaly detected"
    assert result["anomaly_score"] == pytest.approx(-0.2)


def test_predict_for_day_unknown_meter(
    mock_db,
    target_date,
    baselines,
):
    with pytest.raises(
        ValueError,
        match="No anomaly model found for meter 999",
    ):
        AnomalyService.predict_for_day(
            mock_db,
            999,
            target_date,
            {},
            baselines,
        )

    mock_db.query.assert_not_called()


def test_predict_for_day_incomplete_readings(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
):
    query_result = mock_db.query.return_value.filter.return_value.order_by.return_value
    query_result.all.return_value = []

    with pytest.raises(
        ValueError,
        match="Expected 96 readings",
    ):
        AnomalyService.predict_for_day(
            mock_db,
            meter_id,
            target_date,
            models,
            baselines,
        )


@pytest.mark.parametrize("reading_count", [1, 48, 95, 97])
def test_predict_for_day_invalid_reading_count(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
    readings,
    reading_count,
):
    test_readings = readings[:reading_count]

    # The fixture contains only 96 readings.
    # Add one extra reading to test the 97-reading case.
    if reading_count == 97:
        test_readings.append(
            MagicMock(
                meter_id=meter_id,
                reading_timestamp=(
                    readings[-1].reading_timestamp + timedelta(minutes=15)
                ),
                energy_kwh=0.05,
            )
        )

    query_result = mock_db.query.return_value.filter.return_value.order_by.return_value
    query_result.all.return_value = test_readings

    with pytest.raises(
        ValueError,
        match="Expected 96 readings",
    ):
        AnomalyService.predict_for_day(
            mock_db,
            meter_id,
            target_date,
            models,
            baselines,
        )


def test_predict_for_day_feature_generation_failure(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
):
    empty_features = pd.DataFrame(columns=["meter_id", "date", *ANOMALY_FEATURES])

    with patch(
        "app.services.anomaly_service.create_daily_anomaly_features",
        return_value=empty_features,
    ):
        with pytest.raises(
            ValueError,
            match="Could not generate features for the requested day",
        ):
            AnomalyService.predict_for_day(
                mock_db,
                meter_id,
                target_date,
                models,
                baselines,
            )


def test_predict_for_day_wrong_meter_features(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
    valid_features,
):
    valid_features.loc[0, "meter_id"] = 2

    with patch(
        "app.services.anomaly_service.create_daily_anomaly_features",
        return_value=valid_features,
    ):
        with pytest.raises(
            ValueError,
            match="Could not generate features for the requested day",
        ):
            AnomalyService.predict_for_day(
                mock_db,
                meter_id,
                target_date,
                models,
                baselines,
            )


def test_predict_for_day_wrong_date_features(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
    valid_features,
):
    valid_features.loc[0, "date"] = pd.Timestamp("2026-10-27")

    with patch(
        "app.services.anomaly_service.create_daily_anomaly_features",
        return_value=valid_features,
    ):
        with pytest.raises(
            ValueError,
            match="Could not generate features for the requested day",
        ):
            AnomalyService.predict_for_day(
                mock_db,
                meter_id,
                target_date,
                models,
                baselines,
            )


@pytest.mark.parametrize(
    "invalid_value",
    [np.nan, np.inf, -np.inf],
)
def test_predict_for_day_invalid_generated_features(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
    valid_features,
    invalid_value,
):
    valid_features.loc[0, ANOMALY_FEATURES[0]] = invalid_value

    with patch(
        "app.services.anomaly_service.create_daily_anomaly_features",
        return_value=valid_features,
    ):
        with pytest.raises(
            ValueError,
            match="Generated features contain invalid values",
        ):
            AnomalyService.predict_for_day(
                mock_db,
                meter_id,
                target_date,
                models,
                baselines,
            )


def test_predict_for_day_model_receives_expected_features(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
    valid_features,
):
    with patch(
        "app.services.anomaly_service.create_daily_anomaly_features",
        return_value=valid_features,
    ):
        AnomalyService.predict_for_day(
            mock_db,
            meter_id,
            target_date,
            models,
            baselines,
        )

    model_input = models[1].predict.call_args.args[0]

    assert list(model_input.columns) == ANOMALY_FEATURES
    assert len(model_input) == 1


def test_predict_for_day_calls_feature_engineering(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
    valid_features,
):
    with patch(
        "app.services.anomaly_service.create_daily_anomaly_features",
        return_value=valid_features,
    ) as feature_function:
        AnomalyService.predict_for_day(
            mock_db,
            meter_id,
            target_date,
            models,
            baselines,
        )

    feature_function.assert_called_once()

    args = feature_function.call_args.args

    assert isinstance(args[0], pd.DataFrame)
    pd.testing.assert_frame_equal(args[1], baselines["hourly_baselines"])
    pd.testing.assert_frame_equal(args[2], baselines["seasonal_baselines"])


def test_predict_for_day_model_methods_called_once(
    mock_db,
    meter_id,
    target_date,
    models,
    baselines,
    valid_features,
):
    with patch(
        "app.services.anomaly_service.create_daily_anomaly_features",
        return_value=valid_features,
    ):
        AnomalyService.predict_for_day(
            mock_db,
            meter_id,
            target_date,
            models,
            baselines,
        )

    models[1].predict.assert_called_once()
    models[1].decision_function.assert_called_once()


def test_predict_for_live_readings_high_consumption():
    db = MagicMock()

    latest_query = MagicMock()
    reading_query = MagicMock()

    latest_query.group_by.return_value.subquery.return_value = MagicMock()

    reading = MagicMock(
        meter_id=1,
        reading_timestamp=datetime(2026, 11, 18, 15, 30),
        energy_kwh=0.20,
    )

    reading_query.join.return_value.order_by.return_value.all.return_value = [reading]

    db.query.side_effect = [latest_query, reading_query]

    baselines = {
        "hourly_baselines": pd.DataFrame(
            {
                "meter_id": [1],
                "month": [11],
                "hour": [15],
                "hourly_baseline_kwh": [0.0434395],
            }
        )
    }

    with patch("app.services.anomaly_service.and_"):
        result = AnomalyService.predict_for_live_readings(db, baselines)

    assert len(result) == 1
    assert result[0]["is_anomaly"] is True
    assert result[0]["status"] == "High consumption detected"
    assert result[0]["excess_kwh"] == pytest.approx(0.1565605)


def test_predict_for_live_readings_normal_consumption():
    db = MagicMock()

    latest_query = MagicMock()
    reading_query = MagicMock()

    latest_query.group_by.return_value.subquery.return_value = MagicMock()

    reading = MagicMock(
        meter_id=1,
        reading_timestamp=datetime(2026, 11, 18, 15, 30),
        energy_kwh=0.048613,
    )

    reading_query.join.return_value.order_by.return_value.all.return_value = [reading]

    db.query.side_effect = [latest_query, reading_query]

    baselines = {
        "hourly_baselines": pd.DataFrame(
            {
                "meter_id": [1],
                "month": [11],
                "hour": [15],
                "hourly_baseline_kwh": [0.0434395],
            }
        )
    }

    with patch("app.services.anomaly_service.and_"):
        result = AnomalyService.predict_for_live_readings(db, baselines)

    assert len(result) == 1
    assert result[0]["is_anomaly"] is False
    assert result[0]["status"] == "Normal"


def test_predict_for_live_readings_missing_baseline():
    db = MagicMock()

    latest_query = MagicMock()
    reading_query = MagicMock()

    latest_query.group_by.return_value.subquery.return_value = MagicMock()

    reading = MagicMock(
        meter_id=1,
        reading_timestamp=datetime(2026, 11, 18, 15, 30),
        energy_kwh=0.20,
    )

    reading_query.join.return_value.order_by.return_value.all.return_value = [reading]

    db.query.side_effect = [latest_query, reading_query]

    baselines = {
        "hourly_baselines": pd.DataFrame(
            columns=[
                "meter_id",
                "month",
                "hour",
                "hourly_baseline_kwh",
            ]
        )
    }

    with patch("app.services.anomaly_service.and_"):
        result = AnomalyService.predict_for_live_readings(db, baselines)

    assert result == []
