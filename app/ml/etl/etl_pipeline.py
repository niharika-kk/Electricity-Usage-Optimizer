from datetime import date, datetime
from pathlib import Path
from typing import cast

import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.ml.preprocessing import (
    aggregate_monthly_data,
    preprocess_data,
)
from app.models.cleaned_daily_consumption import CleanedDailyConsumption
from app.models.cleaned_monthly_consumption import CleanedMonthlyConsumption
from app.models.meter_reading import MeterReading


def extract_data(db: Session) -> pd.DataFrame:
    """Extract historical meter readings from PostgreSQL."""

    statement = (
        select(
            MeterReading.meter_id,
            MeterReading.reading_timestamp,
            MeterReading.energy_kwh,
            MeterReading.reading_source,
            MeterReading.avg_voltage,
            MeterReading.avg_current,
            MeterReading.frequency_hz,
        )
        .where(MeterReading.reading_source == "historical")
        .order_by(
            MeterReading.meter_id,
            MeterReading.reading_timestamp,
        )
    )

    readings = db.execute(statement).mappings().all()
    dataframe = cast(pd.DataFrame, pd.DataFrame(readings))

    print(f"Extracted {len(dataframe)} historical readings.")

    return dataframe


def transform_data(data: pd.DataFrame) -> pd.DataFrame:
    """Validate readings and aggregate them into daily consumption."""

    if data.empty:
        raise ValueError("No meter readings available for transformation.")

    transformed = data.copy()

    required_columns = [
        "meter_id",
        "reading_timestamp",
        "energy_kwh",
    ]

    if transformed[required_columns].isnull().any().any():
        raise ValueError("Missing values found in required columns.")

    transformed["reading_timestamp"] = pd.to_datetime(transformed["reading_timestamp"])
    transformed["energy_kwh"] = pd.to_numeric(
        transformed["energy_kwh"],
        errors="coerce",
    )

    if transformed["energy_kwh"].isnull().any():
        raise ValueError("Invalid energy consumption values found.")

    duplicate_count = transformed.duplicated(
        subset=["meter_id", "reading_timestamp"]
    ).sum()

    if duplicate_count > 0:
        raise ValueError(f"Found {duplicate_count} duplicate readings.")

    if (transformed["energy_kwh"] < 0).any():
        raise ValueError("Negative energy consumption found.")

    transformed["date"] = transformed["reading_timestamp"].dt.date

    daily = transformed.groupby(["meter_id", "date"]).agg(
        reading_count=("energy_kwh", "count"),
        first_reading=("reading_timestamp", "min"),
        last_reading=("reading_timestamp", "max"),
        daily_consumption_kwh=("energy_kwh", "sum"),
    )

    interval_valid = (
        transformed.groupby(["meter_id", "date"])["reading_timestamp"]
        .apply(
            lambda timestamps: (
                timestamps.sort_values()
                .diff()
                .dropna()
                .eq(pd.Timedelta(minutes=15))
                .all()
            )
        )
        .rename("valid_intervals")
    )

    daily = daily.join(interval_valid)

    complete_days = (
        (daily["reading_count"] == 96)
        & (daily["first_reading"].dt.hour == 0)
        & (daily["first_reading"].dt.minute == 0)
        & (daily["last_reading"].dt.hour == 23)
        & (daily["last_reading"].dt.minute == 45)
        & daily["valid_intervals"]
    )

    incomplete_count = int((~complete_days).sum())

    daily = daily.loc[complete_days].reset_index()

    if daily.empty:
        raise ValueError("No complete daily records available.")

    dates = pd.to_datetime(daily["date"])

    daily["day"] = dates.dt.day
    daily["month"] = dates.dt.month
    daily["year"] = dates.dt.year
    daily["day_of_week"] = dates.dt.day_of_week
    daily["is_weekend"] = dates.dt.day_of_week >= 5

    daily = daily[
        [
            "meter_id",
            "date",
            "day",
            "month",
            "year",
            "day_of_week",
            "is_weekend",
            "daily_consumption_kwh",
        ]
    ]

    daily["daily_consumption_kwh"] = daily["daily_consumption_kwh"].round(6)

    print(f"Complete daily records: {len(daily)}")
    print(f"Incomplete daily groups excluded: {incomplete_count}")

    return cast(pd.DataFrame, daily)


def load_daily_data(db: Session, data: pd.DataFrame) -> None:
    """Load cleaned daily consumption into PostgreSQL."""

    records = [
        {
            "meter_id": int(cast(int, row.meter_id)),
            "date": pd.to_datetime(cast(date | datetime | str, row.date)).date(),
            "daily_consumption_kwh": float(cast(float, row.daily_consumption_kwh)),
        }
        for row in data.itertuples(index=False)
    ]

    if not records:
        raise ValueError("No daily records available to load.")

    statement = insert(CleanedDailyConsumption).values(records)

    statement = statement.on_conflict_do_update(
        index_elements=["meter_id", "date"],
        set_={
            "daily_consumption_kwh": statement.excluded.daily_consumption_kwh,
        },
    )

    db.execute(statement)

    print(f"Daily records loaded: {len(records)}")


def load_monthly_data(db: Session, data: pd.DataFrame) -> None:
    """Load cleaned monthly consumption into PostgreSQL."""

    records = [
        {
            "meter_id": int(cast(int, row.meter_id)),
            "month_start": pd.to_datetime(
                cast(date | datetime | str, row.month_start)
            ).date(),
            "monthly_consumption_kwh": float(cast(float, row.monthly_consumption_kwh)),
        }
        for row in data.itertuples(index=False)
    ]

    if not records:
        raise ValueError("No monthly records available to load.")

    statement = insert(CleanedMonthlyConsumption).values(records)

    statement = statement.on_conflict_do_update(
        index_elements=["meter_id", "month_start"],
        set_={
            "monthly_consumption_kwh": statement.excluded.monthly_consumption_kwh,
        },
    )

    db.execute(statement)

    print(f"Monthly records loaded: {len(records)}")


def run_etl(db: Session) -> None:
    """Run the complete ETL pipeline using an existing database session."""

    try:
        # Extraction
        raw_data = extract_data(db)

        # Transformation
        daily_data = transform_data(raw_data)

        # Preprocessing
        processed_data = preprocess_data(daily_data)

        # Monthly aggregation
        monthly_data = aggregate_monthly_data(processed_data)

        # Load cleaned datasets
        load_daily_data(db, processed_data)
        load_monthly_data(db, monthly_data)

        # Commit both datasets together
        db.commit()

        print("\nETL pipeline completed successfully.")
        print("\nCleaned daily dataset shape:")
        print(processed_data.shape)
        print("\nCleaned monthly dataset shape:")
        print(monthly_data.shape)

    except Exception:
        db.rollback()
        raise


if __name__ == "__main__":
    REPORTS_DIR = Path("app/ml/reports")
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    db = SessionLocal()

    try:
        run_etl(db)

    except Exception:
        raise

    finally:
        db.close()
