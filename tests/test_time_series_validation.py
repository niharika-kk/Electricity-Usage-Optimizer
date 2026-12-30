import numpy as np
import pandas as pd
import pytest

from app.ml.forecasting import time_series_validation


class DummyModel:
    """Simple model for testing cross-validation."""

    def predict(self, data):
        return np.zeros(len(data))


def sample_data(months=12):
    records = []

    for month in range(months):
        month_start = pd.Timestamp("2025-01-01") + pd.DateOffset(months=month)

        target_month_date = month_start + pd.DateOffset(months=1)
        target_month = target_month_date.month

        for meter_id in [1, 3]:
            consumption = 100 + month * 10 + meter_id

            records.append(
                {
                    "meter_id": meter_id,
                    "month_start": month_start,
                    "current_month_consumption": consumption,
                    "lag_1": consumption - 5,
                    "lag_2": consumption - 10,
                    "lag_3": consumption - 15,
                    "target_next_month": consumption + 8,
                    "target_month": target_month,
                    "month_sin": np.sin(2 * np.pi * target_month / 12),
                    "month_cos": np.cos(2 * np.pi * target_month / 12),
                    "lag_12": consumption - 100,
                    "has_lag_12": 1,
                }
            )

    return pd.DataFrame(records)


@pytest.fixture
def mock_train_models(monkeypatch):
    def fake_train_models(x_train, y_train):
        return (
            DummyModel(),
            DummyModel(),
            DummyModel(),
            DummyModel(),
        )

    monkeypatch.setattr(
        time_series_validation,
        "train_models",
        fake_train_models,
    )


def test_evaluate_time_series_cv_success(mock_train_models):
    data = sample_data()

    results, summary = time_series_validation.evaluate_time_series_cv(
        data,
        train_ratio=0.75,
        n_splits=3,
    )

    assert len(results) == 15
    assert len(summary) == 5

    assert results["Fold"].nunique() == 3

    assert set(results["Model"]) == {
        "Naive Baseline",
        "Linear Regression",
        "Decision Tree",
        "Random Forest",
        "Gradient Boosting",
    }


def test_evaluate_time_series_cv_uses_chronological_folds(mock_train_models):
    data = sample_data()

    results, _ = time_series_validation.evaluate_time_series_cv(
        data,
        train_ratio=0.75,
        n_splits=3,
    )

    assert results["Fold"].is_monotonic_increasing
    assert results["Fold"].drop_duplicates().tolist() == [1, 2, 3]


def test_evaluate_time_series_cv_does_not_modify_input(mock_train_models):
    data = sample_data()
    original = data.copy(deep=True)

    time_series_validation.evaluate_time_series_cv(
        data,
        train_ratio=0.75,
        n_splits=3,
    )

    pd.testing.assert_frame_equal(data, original)


def test_invalid_month_values_raise_error(mock_train_models):
    data = sample_data()

    data.loc[0, "target_month"] = 13

    with pytest.raises(ValueError, match="month"):
        time_series_validation.evaluate_time_series_cv(data)


def test_insufficient_training_months_raise_error(mock_train_models):
    data = sample_data(months=4)

    with pytest.raises(
        ValueError,
        match="Insufficient training months for cross-validation",
    ):
        time_series_validation.evaluate_time_series_cv(
            data,
            n_splits=3,
        )
