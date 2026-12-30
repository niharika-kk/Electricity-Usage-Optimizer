import pandas as pd
import pytest
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor

from app.ml.forecasting.model_evaluation import evaluate_models


@pytest.fixture
def sample_models():
    x_train = pd.DataFrame(
        {
            "current_month_consumption": [100, 110, 120, 130, 140],
            "lag_1": [90, 100, 110, 120, 130],
            "lag_2": [80, 90, 100, 110, 120],
            "lag_3": [70, 80, 90, 100, 110],
        }
    )
    y_train = pd.Series([110, 120, 130, 140, 150])

    linear_model = LinearRegression().fit(x_train, y_train)
    decision_tree_model = DecisionTreeRegressor(random_state=42).fit(x_train, y_train)
    random_forest_model = RandomForestRegressor(n_estimators=10, random_state=42).fit(
        x_train, y_train
    )
    gradient_boosting_model = GradientBoostingRegressor(random_state=42).fit(
        x_train, y_train
    )

    return (
        linear_model,
        decision_tree_model,
        random_forest_model,
        gradient_boosting_model,
    )


@pytest.fixture
def sample_test_data():
    x_test = pd.DataFrame(
        {
            "current_month_consumption": [150, 160, 170],
            "lag_1": [140, 150, 160],
            "lag_2": [130, 140, 150],
            "lag_3": [120, 130, 140],
        }
    )
    y_test = pd.Series([160, 170, 180])

    return x_test, y_test


def test_evaluate_models_success(sample_models, sample_test_data):
    results = evaluate_models(*sample_models, *sample_test_data)

    assert len(results) == 5
    assert results["Model"].tolist() == [
        "Naive Baseline",
        "Linear Regression",
        "Decision Tree",
        "Random Forest",
        "Gradient Boosting",
    ]


def test_evaluate_models_result_columns(sample_models, sample_test_data):
    results = evaluate_models(*sample_models, *sample_test_data)

    assert results.columns.tolist() == [
        "Model",
        "MAE",
        "RMSE",
        "R2 Score",
    ]


def test_evaluate_models_metrics_are_non_negative(sample_models, sample_test_data):
    results = evaluate_models(*sample_models, *sample_test_data)

    assert (results["MAE"] >= 0).all()
    assert (results["RMSE"] >= 0).all()


def test_evaluate_models_baseline_metrics(sample_models, sample_test_data):
    results = evaluate_models(*sample_models, *sample_test_data)

    baseline = results[results["Model"] == "Naive Baseline"].iloc[0]

    assert baseline["MAE"] == pytest.approx(10.0)
    assert baseline["RMSE"] == pytest.approx(10.0)
    assert baseline["R2 Score"] == pytest.approx(-0.5)


def test_evaluate_models_empty_features(sample_models):
    x_test = pd.DataFrame(columns=["current_month_consumption"])
    y_test = pd.Series(dtype=float)

    with pytest.raises(ValueError, match="Testing dataset is empty"):
        evaluate_models(*sample_models, x_test, y_test)


def test_evaluate_models_empty_targets(sample_models):
    x_test = pd.DataFrame({"current_month_consumption": [100, 110]})
    y_test = pd.Series(dtype=float)

    with pytest.raises(ValueError, match="Testing dataset is empty"):
        evaluate_models(*sample_models, x_test, y_test)


def test_evaluate_models_different_lengths(sample_models):
    x_test = pd.DataFrame({"current_month_consumption": [100, 110, 120]})
    y_test = pd.Series([110, 120])

    with pytest.raises(
        ValueError,
        match="Testing features and targets have different lengths",
    ):
        evaluate_models(*sample_models, x_test, y_test)


def test_evaluate_models_single_record(sample_models):
    x_test = pd.DataFrame({"current_month_consumption": [100]})
    y_test = pd.Series([110])

    with pytest.raises(
        ValueError,
        match="At least two testing records are required",
    ):
        evaluate_models(*sample_models, x_test, y_test)


def test_evaluate_models_missing_feature_values(sample_models, sample_test_data):
    x_test, y_test = sample_test_data
    x_test.loc[0, "current_month_consumption"] = float("nan")

    with pytest.raises(
        ValueError,
        match="Testing data contains missing values",
    ):
        evaluate_models(*sample_models, x_test, y_test)


def test_evaluate_models_missing_target_values(sample_models, sample_test_data):
    x_test, y_test = sample_test_data
    y_test.loc[0] = float("nan")

    with pytest.raises(
        ValueError,
        match="Testing data contains missing values",
    ):
        evaluate_models(*sample_models, x_test, y_test)
