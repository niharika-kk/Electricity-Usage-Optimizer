import pandas as pd


def create_prediction_comparison(
    test_metadata: pd.DataFrame,
    y_test: pd.Series,
    predictions: dict[str, pd.Series],
) -> pd.DataFrame:
    """Compare actual consumption with model predictions."""

    if test_metadata.empty or y_test.empty:
        raise ValueError("Testing data cannot be empty.")

    if len(test_metadata) != len(y_test):
        raise ValueError("Metadata and actual values have different lengths.")

    if test_metadata.isnull().any().any() or y_test.isnull().any():
        raise ValueError("Testing data contains missing values.")

    comparison = test_metadata.reset_index(drop=True).copy()

    comparison["actual_consumption_kwh"] = y_test.reset_index(drop=True)

    for model_name, predicted_values in predictions.items():
        if len(predicted_values) != len(y_test):
            raise ValueError(
                f"{model_name} predictions have an incorrect number of records."
            )

        comparison[f"{model_name}_prediction"] = predicted_values

        comparison[f"{model_name}_absolute_error"] = (
            comparison["actual_consumption_kwh"]
            - comparison[f"{model_name}_prediction"]
        ).abs()

    return comparison
