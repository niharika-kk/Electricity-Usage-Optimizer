import random
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.database import SessionLocal
from app.models.meter import Meter
from app.models.meter_reading import MeterReading
from scripts.generate_historical_readings import generate_reading

SAMPLE_SIZE = 10
METER_ID = 1


def main() -> None:
    db = SessionLocal()

    try:
        meter = db.scalar(select(Meter).where(Meter.id == METER_ID))

        if meter is None:
            print(f"Meter {METER_ID} was not found.")
            return

        latest_timestamp = db.scalar(
            select(func.max(MeterReading.reading_timestamp)).where(
                MeterReading.meter_id == meter.id
            )
        )

        if latest_timestamp is None:
            print(f"No existing readings found for meter {METER_ID}.")
            return

        timestamp = latest_timestamp + timedelta(minutes=15)
        rng = random.Random()

        sample_readings = []

        for _ in range(SAMPLE_SIZE):
            reading = generate_reading(
                meter_id=meter.id,
                timestamp=timestamp,
                rng=rng,
            )
            reading["reading_source"] = "simulated_live"
            sample_readings.append(reading)
            timestamp += timedelta(minutes=15)

        statement = (
            pg_insert(MeterReading)
            .values(sample_readings)
            .on_conflict_do_nothing(index_elements=["meter_id", "reading_timestamp"])
        )

        result = db.execute(statement)
        db.commit()

        print(f"Meter: {meter.meter_number}")
        print(f"Simulated readings prepared: {SAMPLE_SIZE}")
        print(f"New rows inserted: {result.rowcount}")

        saved_readings = db.scalars(
            select(MeterReading)
            .where(
                MeterReading.meter_id == meter.id,
                MeterReading.reading_timestamp > latest_timestamp,
            )
            .order_by(MeterReading.reading_timestamp)
        ).all()

        print("\nSaved simulated readings:")
        print(f"{'ID':>5} | {'Timestamp':19} | {'Energy kWh':>10} | {'Source':15}")
        print("-" * 65)

        for reading in saved_readings:
            print(
                f"{reading.id:>5} | "
                f"{reading.reading_timestamp:%Y-%m-%d %H:%M} | "
                f"{reading.energy_kwh:>10} | "
                f"{reading.reading_source:15}"
            )

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
