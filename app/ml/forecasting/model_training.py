import pandas as pd
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeRegressor


def train_models(
    x_train: pd.DataFrame,
    y_train: pd.Series,
) -> tuple[
    LinearRegression,
    DecisionTreeRegressor,
    RandomForestRegressor,
    GradientBoostingRegressor,
]:
    """Train regression models for electricity consumption prediction."""

    if x_train.empty or y_train.empty:
        raise ValueError("Training dataset cannot be empty.")

    if len(x_train) != len(y_train):
        raise ValueError("Features and target must have the same number of records.")

    if x_train.isnull().any().any() or y_train.isnull().any():
        raise ValueError("Training data contains missing values.")

    # Train Linear Regression.
    linear_model = LinearRegression()
    linear_model.fit(x_train, y_train)

    print("Linear Regression model training completed.")

    # Train Decision Tree.
    decision_tree_model = DecisionTreeRegressor(
        max_depth=3,
        random_state=42,
    )
    decision_tree_model.fit(x_train, y_train)

    print("Decision Tree model training completed.")

    # Train Random Forest.
    random_forest_model = RandomForestRegressor(
        n_estimators=100,
        random_state=42,
    )
    random_forest_model.fit(x_train, y_train)

    print("Random Forest model training completed.")

    # Train Gradient Boosting.
    gradient_boosting_model = GradientBoostingRegressor(
        n_estimators=50,
        learning_rate=0.05,
        max_depth=2,
        random_state=42,
    )
    gradient_boosting_model.fit(x_train, y_train)

    print("Gradient Boosting model training completed.")

    return (
        linear_model,
        decision_tree_model,
        random_forest_model,
        gradient_boosting_model,
    )
