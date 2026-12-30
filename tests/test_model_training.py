import numpy as np
import pandas as pd
import pytest
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor

from app.ml.forecasting.model_training import train_models


@pytest.fixture
def sample_training_data():
    x_train = pd.DataFrame(
        {
            "meter_id": [1, 1, 1, 1, 1, 3, 3, 3],
            "current_month_consumption": [100, 110, 120, 130, 140, 150, 160, 170],
            "lag_1": [90, 100, 110, 120, 130, 140, 150, 160],
            "lag_2": [80, 90, 100, 110, 120, 130, 140, 150],
            "lag_3": [70, 80, 90, 100, 110, 120, 130, 140],
        }
    )

    y_train = pd.Series([110, 120, 130, 140, 150, 160, 170, 180])

    return x_train, y_train


def test_train_models_success(sample_training_data):
    x_train, y_train = sample_training_data

    models = train_models(x_train, y_train)

    assert len(models) == 4


def test_train_models_returns_correct_model_types(sample_training_data):
    x_train, y_train = sample_training_data

    linear, decision_tree, random_forest, gradient_boosting = train_models(
        x_train, y_train
    )

    assert isinstance(linear, LinearRegression)
    assert isinstance(decision_tree, DecisionTreeRegressor)
    assert isinstance(random_forest, RandomForestRegressor)
    assert isinstance(gradient_boosting, GradientBoostingRegressor)


def test_train_models_can_make_predictions(sample_training_data):
    x_train, y_train = sample_training_data

    models = train_models(x_train, y_train)

    for model in models:
        predictions = model.predict(x_train)

        assert len(predictions) == len(y_train)
        assert np.isfinite(predictions).all()


def test_train_models_empty_features():
    x_train = pd.DataFrame()
    y_train = pd.Series([100, 110])

    with pytest.raises(
        ValueError,
        match="Training dataset cannot be empty",
    ):
        train_models(x_train, y_train)


def test_train_models_empty_targets():
    x_train = pd.DataFrame({"consumption": [100, 110]})
    y_train = pd.Series(dtype=float)

    with pytest.raises(
        ValueError,
        match="Training dataset cannot be empty",
    ):
        train_models(x_train, y_train)


def test_train_models_different_lengths():
    x_train = pd.DataFrame({"consumption": [100, 110, 120]})
    y_train = pd.Series([110, 120])

    with pytest.raises(
        ValueError,
        match="Features and target must have the same number of records",
    ):
        train_models(x_train, y_train)


def test_train_models_missing_feature_values(sample_training_data):
    x_train, y_train = sample_training_data
    x_train.loc[0, "current_month_consumption"] = np.nan

    with pytest.raises(
        ValueError,
        match="Training data contains missing values",
    ):
        train_models(x_train, y_train)


def test_train_models_missing_target_values(sample_training_data):
    x_train, y_train = sample_training_data
    y_train.loc[0] = np.nan

    with pytest.raises(
        ValueError,
        match="Training data contains missing values",
    ):
        train_models(x_train, y_train)
