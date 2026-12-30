import random
from typing import cast

import pandas as pd

START_TIMESTAMP = pd.Timestamp("2024-10-29 09:00:00")
EXPECTED_READINGS = 730 * 96


def create_synthetic_event_labels(
    readings: pd.DataFrame,
) -> pd.DataFrame:
    """Reconstruct injected synthetic events by replaying generator logic."""

    required_columns = {
        "meter_id",
        "reading_timestamp",
    }

    if readings.empty:
        raise ValueError("Historical readings cannot be empty.")

    if not required_columns.issubset(readings.columns):
        raise ValueError("Historical readings are missing required columns.")

    data = readings[["meter_id", "reading_timestamp"]].copy()

    data["reading_timestamp"] = pd.to_datetime(
        data["reading_timestamp"],
        errors="raise",
    )

    if data.duplicated(subset=["meter_id", "reading_timestamp"]).any():
        raise ValueError("Duplicate meter timestamps found.")

    data = data.sort_values(["meter_id", "reading_timestamp"])

    event_records = []

    for meter_id, meter_data in data.groupby("meter_id"):
        meter_id = cast(int, meter_id)
        meter_data = meter_data.reset_index(drop=True)

        if len(meter_data) != EXPECTED_READINGS:
            raise ValueError(
                f"Meter {meter_id} must have {EXPECTED_READINGS} historical readings."
            )

        expected_timestamps = pd.date_range(
            start=START_TIMESTAMP,
            periods=EXPECTED_READINGS,
            freq="15min",
        )

        actual_timestamps = pd.DatetimeIndex(meter_data["reading_timestamp"])

        if not actual_timestamps.equals(expected_timestamps):
            raise ValueError(
                f"Unexpected timestamps or missing intervals for meter {meter_id}."
            )

        rng = random.Random(20261029 + meter_id)

        for timestamp in meter_data["reading_timestamp"]:
            # Reproduce the generator's normal variation.
            rng.uniform(0.75, 1.25)

            synthetic_event = False

            # Reproduce the original event injection condition.
            if (
                timestamp.month in (3, 4, 5, 6)
                and 13 <= (timestamp.hour + timestamp.minute / 60) <= 17
            ):
                synthetic_event = rng.random() < 0.12

                if synthetic_event:
                    rng.uniform(0.08, 0.30)

            # Consume the same random values used for voltage and frequency.
            rng.uniform(220, 240)
            rng.uniform(49.8, 50.2)

            event_records.append(
                {
                    "meter_id": meter_id,
                    "reading_timestamp": timestamp,
                    "synthetic_event": synthetic_event,
                }
            )

    interval_labels = pd.DataFrame(event_records)

    interval_labels["date"] = interval_labels["reading_timestamp"].dt.normalize()

    daily_labels = (
        interval_labels.groupby(["meter_id", "date"])
        .agg(
            synthetic_event=("synthetic_event", "any"),
        )
        .reset_index()
    )

    print("Synthetic event labels reconstructed.")
    print("Daily records:", len(daily_labels))
    print(
        "Daily records with events:",
        daily_labels["synthetic_event"].sum(),
    )

    return daily_labels
