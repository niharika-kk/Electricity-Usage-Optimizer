import app.models  # noqa: F401
from alembic import context
from app.database import Base, engine

config = context.config

# Register all application models with SQLAlchemy metadata.
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Generate SQL migrations without opening a database connection."""
    url = engine.url.render_as_string(hide_password=True)

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations using the application's existing database engine."""
    with engine.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
