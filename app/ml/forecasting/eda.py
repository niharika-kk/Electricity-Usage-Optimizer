from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from sqlalchemy import select

from app.database import SessionLocal
from app.ml.forecasting.feature_engineering import create_features
from app.models.cleaned_monthly_consumption import CleanedMonthlyConsumption

REPORTS_DIR = Path("app/ml/reports")


def load_monthly_data() -> pd.DataFrame:
    """Load cleaned monthly consumption data from PostgreSQL."""

    db = SessionLocal()

    try:
        statement = select(
            CleanedMonthlyConsumption.meter_id,
            CleanedMonthlyConsumption.month_start,
            CleanedMonthlyConsumption.monthly_consumption_kwh,
        ).order_by(
            CleanedMonthlyConsumption.meter_id,
            CleanedMonthlyConsumption.month_start,
        )

        rows = db.execute(statement).all()

        data = pd.DataFrame(
            rows,
            columns=[
                "meter_id",
                "month_start",
                "monthly_consumption_kwh",
            ],
        )

        if data.empty:
            raise ValueError("No cleaned monthly records found.")

        # Convert PostgreSQL Decimal values into numeric values.
        data["monthly_consumption_kwh"] = pd.to_numeric(
            data["monthly_consumption_kwh"],
            errors="raise",
        ).astype(float)

        data["meter_id"] = data["meter_id"].astype(int)
        data["month_start"] = pd.to_datetime(data["month_start"])

        if data["monthly_consumption_kwh"].isna().any():
            raise ValueError("Monthly consumption contains missing values.")

        if (data["monthly_consumption_kwh"] < 0).any():
            raise ValueError("Negative monthly consumption values found.")

        print(f"Loaded cleaned monthly records: {len(data)}")

        return data

    finally:
        db.close()


def generate_summary_statistics(data: pd.DataFrame) -> None:
    """Generate overall and meter-wise consumption statistics."""

    print("\nOverall Monthly Consumption Statistics:")
    print(data["monthly_consumption_kwh"].describe().round(2))

    print("\nMeter-wise Monthly Consumption Statistics:")

    meter_summary = (
        data.groupby("meter_id")["monthly_consumption_kwh"]
        .agg(
            average="mean",
            minimum="min",
            maximum="max",
            median="median",
            standard_deviation="std",
        )
        .round(2)
    )

    print(meter_summary)


def plot_monthly_consumption(data: pd.DataFrame) -> None:
    """Plot monthly electricity consumption for each meter."""

    plt.figure(figsize=(12, 6))

    for meter_id, meter_data in data.groupby("meter_id"):
        plt.plot(
            meter_data["month_start"],
            meter_data["monthly_consumption_kwh"],
            marker="o",
            label=f"Meter {meter_id}",
        )

    plt.title("Monthly Electricity Consumption by Meter")
    plt.xlabel("Month")
    plt.ylabel("Consumption (kWh)")
    plt.legend(title="Meters")
    plt.xticks(rotation=45)
    plt.grid(True)
    plt.tight_layout()

    plt.savefig(
        REPORTS_DIR / "monthly_consumption_trend.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


def plot_consumption_distribution(data: pd.DataFrame) -> None:
    """Plot the distribution of monthly electricity consumption."""

    plt.figure(figsize=(10, 6))

    plt.hist(
        data["monthly_consumption_kwh"],
        bins=15,
        edgecolor="black",
    )

    plt.title("Distribution of Monthly Electricity Consumption")
    plt.xlabel("Monthly Consumption (kWh)")
    plt.ylabel("Number of Months")
    plt.grid(axis="y")
    plt.tight_layout()

    plt.savefig(
        REPORTS_DIR / "consumption_distribution.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


def plot_meter_consumption_boxplot(data: pd.DataFrame) -> None:
    """Compare monthly consumption distributions across meters."""

    plt.figure(figsize=(10, 6))

    data.boxplot(
        column="monthly_consumption_kwh",
        by="meter_id",
    )

    plt.title("Monthly Consumption Distribution by Meter")
    plt.suptitle("")
    plt.xlabel("Meter ID")
    plt.ylabel("Monthly Consumption (kWh)")
    plt.grid(axis="y")
    plt.tight_layout()

    plt.savefig(
        REPORTS_DIR / "meter_consumption_boxplot.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


def analyze_feature_correlation(data: pd.DataFrame) -> None:
    """Analyze correlations between consumption and lag features."""

    featured_data = create_features(data)

    columns = [
        "monthly_consumption_kwh",
        "lag_1",
        "lag_2",
        "lag_3",
        "target_next_month",
    ]

    correlation = featured_data[columns].corr()

    print("\nFeature Correlation Matrix:")
    print(correlation.round(2))

    # Convert the correlation DataFrame into a numeric NumPy array.
    correlation_values = correlation.to_numpy(dtype=float)

    plt.figure(figsize=(9, 7))

    image = plt.imshow(
        correlation_values,
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
    )

    plt.colorbar(image, label="Correlation")

    plt.xticks(
        range(len(columns)),
        columns,
        rotation=45,
        ha="right",
    )
    plt.yticks(range(len(columns)), columns)

    for row in range(len(columns)):
        for column in range(len(columns)):
            plt.text(
                column,
                row,
                f"{correlation_values[row, column]:.2f}",
                ha="center",
                va="center",
            )

    plt.title("Feature Correlation Heatmap")
    plt.tight_layout()

    plt.savefig(
        REPORTS_DIR / "feature_correlation_heatmap.png",
        dpi=300,
        bbox_inches="tight",
    )
    plt.close()


if __name__ == "__main__":
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    monthly_data = load_monthly_data()

    generate_summary_statistics(monthly_data)
    plot_monthly_consumption(monthly_data)
    plot_consumption_distribution(monthly_data)
    plot_meter_consumption_boxplot(monthly_data)
    analyze_feature_correlation(monthly_data)

    print("\nEDA analysis completed successfully.")
    print(f"EDA reports saved in: {REPORTS_DIR}")
