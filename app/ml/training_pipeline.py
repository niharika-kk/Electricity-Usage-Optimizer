from pathlib import Path

import joblib  # type: ignore[import-untyped]
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.ml.forecasting.data_split import split_data
from app.ml.forecasting.feature_engineering import create_features
from app.ml.forecasting.model_evaluation import evaluate_models
from app.ml.forecasting.model_training import train_models
from app.ml.forecasting.prediction_analysis import create_prediction_comparison
from app.ml.forecasting.time_series_validation import evaluate_time_series_cv
from app.models.cleaned_monthly_consumption import CleanedMonthlyConsumption


def fetch_monthly_data(db: Session) -> pd.DataFrame:
    """Fetch cleaned monthly consumption directly from PostgreSQL."""

    statement = select(
        CleanedMonthlyConsumption.meter_id,
        CleanedMonthlyConsumption.month_start,
        CleanedMonthlyConsumption.monthly_consumption_kwh,
    ).order_by(
        CleanedMonthlyConsumption.meter_id,
        CleanedMonthlyConsumption.month_start,
    )

    records = db.execute(statement).mappings().all()
    dataframe = pd.DataFrame(records)

    if dataframe.empty:
        raise ValueError(
            "No cleaned monthly consumption data found in PostgreSQL. "
            "Run the ETL pipeline first."
        )

    dataframe["month_start"] = pd.to_datetime(
        dataframe["month_start"],
        errors="coerce",
    )

    dataframe["monthly_consumption_kwh"] = pd.to_numeric(
        dataframe["monthly_consumption_kwh"],
        errors="coerce",
    )

    # Validate missing or invalid values.
    if dataframe.isnull().any().any():
        raise ValueError("Missing or invalid values found in monthly data.")

    # Validate negative consumption.
    if (dataframe["monthly_consumption_kwh"] < 0).any():
        raise ValueError("Negative monthly consumption found.")

    # Validate duplicate meter-month records.
    if dataframe.duplicated(
        subset=["meter_id", "month_start"],
    ).any():
        raise ValueError("Duplicate meter-month records found.")

    print(
        "Monthly records fetched from PostgreSQL:",
        len(dataframe),
    )

    return dataframe


def save_model(model: object) -> None:
    """Save the trained Random Forest model using Joblib."""

    model_directory = Path(__file__).parent / "models"
    model_directory.mkdir(parents=True, exist_ok=True)

    model_path = model_directory / "random_forest_model.joblib"

    joblib.dump(model, model_path)

    print(f"Random Forest model saved successfully: {model_path}")


def main() -> None:
    """Run model training and evaluation using cleaned PostgreSQL data."""

    db = SessionLocal()

    try:
        # 1. Fetch cleaned monthly data from PostgreSQL.
        monthly_data = fetch_monthly_data(db)

        # 2. Feature engineering.
        featured_data = create_features(monthly_data)

        # 3. Time-series cross-validation.
        print("\nTime-Series Cross-Validation:")
        evaluate_time_series_cv(featured_data)

        # 4. Chronological train-test split.
        x_train, x_test, y_train, y_test = split_data(featured_data)

        # 5. Train machine learning models.
        (
            linear_model,
            decision_tree_model,
            random_forest_model,
            gradient_boosting_model,
        ) = train_models(x_train, y_train)

        # 6. Evaluate models using test data.
        evaluation_results = evaluate_models(
            linear_model,
            decision_tree_model,
            random_forest_model,
            gradient_boosting_model,
            x_test,
            y_test,
        )

        # 7. Generate predictions for test data.
        predictions = {
            "Naive Baseline": x_test["current_month_consumption"].reset_index(
                drop=True
            ),
            "Linear Regression": pd.Series(linear_model.predict(x_test)),
            "Decision Tree": pd.Series(decision_tree_model.predict(x_test)),
            "Random Forest": pd.Series(random_forest_model.predict(x_test)),
            "Gradient Boosting": pd.Series(gradient_boosting_model.predict(x_test)),
        }

        # 8. Prepare test metadata.
        # 8. Prepare test metadata from the feature-engineered dataset.
        metadata_data = featured_data.copy()

        metadata_data["month_start"] = pd.to_datetime(metadata_data["month_start"])

        metadata_data = metadata_data.sort_values(
            ["month_start", "meter_id"]
        ).reset_index(drop=True)

        metadata_data["target_month"] = metadata_data["month_start"] + pd.DateOffset(
            months=1
        )

        target_months = sorted(metadata_data["target_month"].unique())

        train_months_count = int(len(target_months) * 0.7)
        split_month = target_months[train_months_count]

        test_metadata = metadata_data.loc[
            metadata_data["target_month"] >= split_month,
            ["meter_id", "target_month"],
        ].reset_index(drop=True)
        test_metadata = test_metadata[["meter_id", "target_month"]].reset_index(
            drop=True
        )

        # 9. Compare predicted consumption with actual consumption.
        prediction_comparison = create_prediction_comparison(
            test_metadata,
            y_test.reset_index(drop=True),
            predictions,
        )

        # 10. Display prediction analysis.
        print("\nPrediction Analysis:")

        print(
            prediction_comparison.to_string(
                index=False,
                float_format=lambda value: f"{value:.2f}",
            )
        )

        # 11. Display dataset information.
        print("\nDataset Information:")

        print("Training dataset shape:", x_train.shape)
        print("Testing dataset shape:", x_test.shape)
        print("Feature-engineered dataset shape:", featured_data.shape)
        print("Monthly consumption dataset shape:", monthly_data.shape)

        # 12. Display model comparison.
        print("\nModel Comparison:")

        print(evaluation_results.round(3).to_string(index=False))

        # 13. Save the trained Random Forest model.
        save_model(random_forest_model)

    finally:
        db.close()


if __name__ == "__main__":
    main()
