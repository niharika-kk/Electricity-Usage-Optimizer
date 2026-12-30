import os
from collections.abc import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing. Please check your .env file.")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session,]:
    """Provide a database session and close it after use."""

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def update_user_table() -> None:
    """Update the users table with required columns and constraints."""

    statements = [
        """
        ALTER TABLE public.users
        ADD COLUMN IF NOT EXISTS is_active BOOLEAN
        NOT NULL DEFAULT TRUE
        """,
        """
        ALTER TABLE public.users
        ADD COLUMN IF NOT EXISTS role VARCHAR(20)
        NOT NULL DEFAULT 'user'
        """,
        """
        ALTER TABLE public.users
        ADD COLUMN IF NOT EXISTS consumer_number VARCHAR(50)
        """,
        """
        ALTER TABLE public.users
        ADD COLUMN IF NOT EXISTS is_deleted BOOLEAN
        NOT NULL DEFAULT FALSE
        """,
        """
        ALTER TABLE public.users
        ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ
        """,
        """
        UPDATE public.users
        SET consumer_number = 'CONSUMER-' || LPAD(id::TEXT, 6, '0')
        WHERE consumer_number IS NULL
        """,
        """
        CREATE UNIQUE INDEX IF NOT EXISTS uq_users_consumer_number
        ON public.users (consumer_number)
        """,
        """
        ALTER TABLE public.users
        ALTER COLUMN consumer_number SET NOT NULL
        """,
    ]

    with engine.begin() as connection:
        for statement in statements:
            connection.execute(text(statement))

    print("User table updated successfully!")


if __name__ == "__main__":
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT current_database(), current_user"))
            print("Database connection successful!")
            print("Database and user:", result.fetchone())

        update_user_table()

    except Exception as error:  # noqa: BLE001
        print("Database operation failed:", error)
