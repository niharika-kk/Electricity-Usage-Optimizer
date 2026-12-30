import math

import pandas as pd
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.tree import DecisionTreeRegressor


def evaluate_models(
    linear_model: LinearRegression,
    decision_tree_model: DecisionTreeRegressor,
    random_forest_model: RandomForestRegressor,
    gradient_boosting_model: GradientBoostingRegressor,
    x_test: pd.DataFrame,
    y_test: pd.Series,
) -> pd.DataFrame:
    """Evaluate regression models against a naive baseline."""

    if x_test.empty or y_test.empty:
        raise ValueError("Testing dataset is empty.")

    if len(x_test) != len(y_test):
        raise ValueError("Testing features and targets have different lengths.")

    if len(y_test) < 2:
        raise ValueError("At least two testing records are required.")

    if x_test.isnull().any().any() or y_test.isnull().any():
        raise ValueError("Testing data contains missing values.")

    predictions = {
        "Naive Baseline": x_test["current_month_consumption"],
        "Linear Regression": linear_model.predict(x_test),
        "Decision Tree": decision_tree_model.predict(x_test),
        "Random Forest": random_forest_model.predict(x_test),
        "Gradient Boosting": gradient_boosting_model.predict(x_test),
    }

    evaluation_results = []

    for model_name, predicted_values in predictions.items():
        mae = mean_absolute_error(y_test, predicted_values)
        mse = mean_squared_error(y_test, predicted_values)
        rmse = math.sqrt(mse)
        r2 = r2_score(y_test, predicted_values)

        evaluation_results.append(
            {
                "Model": model_name,
                "MAE": mae,
                "RMSE": rmse,
                "R2 Score": r2,
            }
        )

    results = pd.DataFrame(evaluation_results)

    print("\nModel Evaluation Results:")
    print(results.round(3).to_string(index=False))

    return results
