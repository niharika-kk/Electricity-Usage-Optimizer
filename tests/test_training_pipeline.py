from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest

import app.ml.training_pipeline as training_pipeline


@pytest.fixture
def monthly_records():
    return [
        {
            "meter_id": 1,
            "month_start": "2026-01-01",
            "monthly_consumption_kwh": 150.5,
        },
        {
            "meter_id": 1,
            "month_start": "2026-02-01",
            "monthly_consumption_kwh": 160.5,
        },
    ]


@pytest.fixture
def mock_db(monthly_records):
    db = MagicMock()
    db.execute.return_value.mappings.return_value.all.return_value = monthly_records
    return db


def test_fetch_monthly_data_success(mock_db):
    result = training_pipeline.fetch_monthly_data(mock_db)

    assert len(result) == 2
    assert list(result.columns) == [
        "meter_id",
        "month_start",
        "monthly_consumption_kwh",
    ]
    assert pd.api.types.is_datetime64_any_dtype(result["month_start"])
    assert result["monthly_consumption_kwh"].tolist() == [150.5, 160.5]


def test_fetch_monthly_data_empty_database(mock_db):
    mock_db.execute.return_value.mappings.return_value.all.return_value = []

    with pytest.raises(
        ValueError,
        match="No cleaned monthly consumption data found",
    ):
        training_pipeline.fetch_monthly_data(mock_db)


def test_fetch_monthly_data_invalid_consumption(mock_db):
    mock_db.execute.return_value.mappings.return_value.all.return_value = [
        {
            "meter_id": 1,
            "month_start": "2026-01-01",
            "monthly_consumption_kwh": "invalid",
        }
    ]

    with pytest.raises(
        ValueError,
        match="Missing or invalid values found in monthly data.",
    ):
        training_pipeline.fetch_monthly_data(mock_db)


def test_fetch_monthly_data_negative_consumption(mock_db):
    mock_db.execute.return_value.mappings.return_value.all.return_value = [
        {
            "meter_id": 1,
            "month_start": "2026-01-01",
            "monthly_consumption_kwh": -10,
        }
    ]

    with pytest.raises(
        ValueError,
        match="Negative monthly consumption found",
    ):
        training_pipeline.fetch_monthly_data(mock_db)


def test_save_model_success(monkeypatch):
    dump_mock = MagicMock()
    mkdir_mock = MagicMock()

    monkeypatch.setattr(training_pipeline.joblib, "dump", dump_mock)
    monkeypatch.setattr(Path, "mkdir", mkdir_mock)

    model = MagicMock()

    training_pipeline.save_model(model)

    mkdir_mock.assert_called_once_with(parents=True, exist_ok=True)

    dump_mock.assert_called_once()

    saved_model = dump_mock.call_args.args[0]
    saved_path = dump_mock.call_args.args[1]

    assert saved_model is model
    assert saved_path.name == "random_forest_model.joblib"


def test_main_success(monkeypatch):
    db = MagicMock()
    monkeypatch.setattr(training_pipeline, "SessionLocal", MagicMock(return_value=db))

    monthly_data = pd.DataFrame(
        {
            "meter_id": [1] * 10,
            "month_start": pd.date_range(
                "2025-01-01",
                periods=10,
                freq="MS",
            ),
            "monthly_consumption_kwh": [150.0 + index for index in range(10)],
        }
    )

    featured_data = monthly_data.copy()
    featured_data["current_month_consumption"] = featured_data[
        "monthly_consumption_kwh"
    ]

    x_train = pd.DataFrame({"current_month_consumption": [150.0]})
    x_test = pd.DataFrame({"current_month_consumption": [160.0]})
    y_train = pd.Series([155.0])
    y_test = pd.Series([165.0])

    models = [MagicMock() for _ in range(4)]

    for index, model in enumerate(models):
        model.predict.return_value = np.array([160.0 + index])

    evaluation_results = pd.DataFrame({"Model": ["Random Forest"], "MAE": [5.0]})

    prediction_comparison = pd.DataFrame({"Actual": [165.0], "Predicted": [160.0]})

    monkeypatch.setattr(
        training_pipeline,
        "fetch_monthly_data",
        MagicMock(return_value=monthly_data),
    )
    monkeypatch.setattr(
        training_pipeline,
        "create_features",
        MagicMock(return_value=featured_data),
    )
    monkeypatch.setattr(
        training_pipeline,
        "evaluate_time_series_cv",
        MagicMock(),
    )
    monkeypatch.setattr(
        training_pipeline,
        "split_data",
        MagicMock(return_value=(x_train, x_test, y_train, y_test)),
    )
    monkeypatch.setattr(
        training_pipeline,
        "train_models",
        MagicMock(return_value=tuple(models)),
    )
    save_model_mock = MagicMock()
    monkeypatch.setattr(training_pipeline, "save_model", save_model_mock)

    evaluate_models_mock = MagicMock(return_value=evaluation_results)
    monkeypatch.setattr(
        training_pipeline,
        "evaluate_models",
        evaluate_models_mock,
    )

    comparison_mock = MagicMock(return_value=prediction_comparison)
    monkeypatch.setattr(
        training_pipeline,
        "create_prediction_comparison",
        comparison_mock,
    )

    training_pipeline.main()

    db.close.assert_called_once()

    save_model_mock.assert_called_once_with(models[2])

    evaluate_models_mock.assert_called_once_with(
        models[0],
        models[1],
        models[2],
        models[3],
        x_test,
        y_test,
    )

    comparison_mock.assert_called_once()
    assert all(model.predict.called for model in models)


def test_main_closes_database_when_pipeline_fails(monkeypatch):
    db = MagicMock()
    monkeypatch.setattr(training_pipeline, "SessionLocal", MagicMock(return_value=db))

    monkeypatch.setattr(
        training_pipeline,
        "fetch_monthly_data",
        MagicMock(side_effect=ValueError("Database data error")),
    )

    with pytest.raises(ValueError, match="Database data error"):
        training_pipeline.main()

    db.close.assert_called_once()
