import math

import pandas as pd
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import TimeSeriesSplit

from app.ml.forecasting.model_training import train_models


def evaluate_time_series_cv(
    data: pd.DataFrame,
    train_ratio: float = 0.7,
    n_splits: int = 6,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Evaluate regression models using grouped chronological cross-validation."""

    feature_columns = [
        "meter_id",
        "current_month_consumption",
        "lag_1",
        "lag_2",
        "lag_3",
        "target_month",
        "lag_12",
        "has_lag_12",
        "month_sin",
        "month_cos",
    ]

    target_column = "target_next_month"

    required_columns = feature_columns + [
        target_column,
        "month_start",
    ]

    if data.empty:
        raise ValueError("Feature-engineered dataset is empty.")

    if not 0 < train_ratio < 1:
        raise ValueError("Train ratio must be between 0 and 1.")

    if n_splits < 2:
        raise ValueError("At least two cross-validation splits are required.")

    missing_columns = set(required_columns) - set(data.columns)

    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    dataset = data.copy()

    dataset["month_start"] = pd.to_datetime(
        dataset["month_start"],
        errors="coerce",
    )

    if dataset["month_start"].isnull().any():
        raise ValueError("Invalid month values found.")
    dataset["target_month"] = pd.to_numeric(
        dataset["target_month"],
        errors="coerce",
    )

    if (
        dataset["target_month"].isnull().any()
        or (~dataset["target_month"].between(1, 12)).any()
        or (dataset["target_month"] % 1 != 0).any()
    ):
        raise ValueError("Invalid target month values found.")

    dataset["target_month_date"] = dataset["month_start"] + pd.DateOffset(months=1)

    dataset = dataset.sort_values(["target_month_date", "meter_id"]).reset_index(
        drop=True
    )

    # Identify unique target months in chronological order.
    months = sorted(dataset["target_month_date"].unique())

    # Reserve the final portion of months for testing.
    train_months_count = int(len(months) * train_ratio)

    if train_months_count <= n_splits:
        raise ValueError("Insufficient training months for cross-validation.")

    training_months = months[:train_months_count]

    # Cross-validation must never use the reserved test period.
    training_data = dataset[dataset["target_month_date"].isin(training_months)].copy()

    unique_training_months = sorted(training_data["target_month_date"].unique())

    # Each fold validates on two complete target months.
    time_series_split = TimeSeriesSplit(
        n_splits=n_splits,
        test_size=1,
    )

    fold_results = []

    for fold_number, (train_indices, validation_indices) in enumerate(
        time_series_split.split(unique_training_months),
        start=1,
    ):
        fold_train_months = [unique_training_months[index] for index in train_indices]

        fold_validation_months = [
            unique_training_months[index] for index in validation_indices
        ]

        fold_train_data = training_data[
            training_data["target_month_date"].isin(fold_train_months)
        ]

        fold_validation_data = training_data[
            training_data["target_month_date"].isin(fold_validation_months)
        ]

        x_train = fold_train_data[feature_columns]
        y_train = fold_train_data[target_column]

        x_validation = fold_validation_data[feature_columns]
        y_validation = fold_validation_data[target_column]

        if x_train.empty or x_validation.empty:
            raise ValueError(f"Fold {fold_number} has an empty dataset.")

        # Train all four regression models for this fold.
        (
            linear_model,
            decision_tree_model,
            random_forest_model,
            gradient_boosting_model,
        ) = train_models(x_train, y_train)

        # Evaluate models and the naive baseline.
        predictions = {
            "Naive Baseline": x_validation["current_month_consumption"],
            "Linear Regression": linear_model.predict(x_validation),
            "Decision Tree": decision_tree_model.predict(x_validation),
            "Random Forest": random_forest_model.predict(x_validation),
            "Gradient Boosting": gradient_boosting_model.predict(x_validation),
        }

        print(
            f"\nFold {fold_number}: "
            f"Training months = {len(fold_train_months)}, "
            f"Validation months = {len(fold_validation_months)}"
        )

        print(
            "Training period:",
            fold_train_months[0],
            "to",
            fold_train_months[-1],
        )

        print(
            "Validation period:",
            fold_validation_months[0],
            "to",
            fold_validation_months[-1],
        )

        for model_name, predicted_values in predictions.items():
            mae = mean_absolute_error(
                y_validation,
                predicted_values,
            )

            rmse = math.sqrt(
                mean_squared_error(
                    y_validation,
                    predicted_values,
                )
            )

            r2 = r2_score(
                y_validation,
                predicted_values,
            )

            fold_results.append(
                {
                    "Fold": fold_number,
                    "Model": model_name,
                    "MAE": mae,
                    "RMSE": rmse,
                    "R2 Score": r2,
                }
            )

    results = pd.DataFrame(fold_results)

    summary = results.groupby("Model")[["MAE", "RMSE", "R2 Score"]].mean().reset_index()

    print("\nCross-Validation Results:")
    print(results.round(3).to_string(index=False))

    print("\nAverage Cross-Validation Results:")
    print(summary.round(3).to_string(index=False))

    return results, summary
