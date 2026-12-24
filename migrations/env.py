"""Configure schema migrations for development and isolated testing."""

# Configure migration logging.
from logging.config import fileConfig

# Provide database connectivity and connection URL inspection.
from sqlalchemy import create_engine, pool
from sqlalchemy.engine import make_url

# Provides the Alembic migration execution context.
from alembic import context

# Provides separate development and test database configuration.
from app.core.config import (
    MigrationSettings,
    TestDatabaseSettings,
)

# Provides shared ORM metadata for schema discovery.
from app.db.base import Base

# Register all database models for migration discovery.
from app.models.product import Product
from app.models.inventory import Inventory
from app.models.user import User
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order
from app.models.order_item import OrderItem
from app.models.payment import Payment
from app.models.idempotency_key import IdempotencyKey


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


# Determine the explicitly selected migration environment.
environment = context.get_x_argument(
    as_dictionary=True
).get("environment", "development")


if environment == "development":
    settings = MigrationSettings()
    database_url = settings.migration_database_url.get_secret_value()

elif environment == "test":
    settings = TestDatabaseSettings()

    database_url = (
        settings.test_migration_database_url.get_secret_value()
    )

    # Prevent accidental migrations against the development database.
    parsed_url = make_url(database_url)

    if (
        parsed_url.database != "transorix_test_db"
        or parsed_url.username != "transorix_test_migrator"
        or parsed_url.host not in {"localhost", "127.0.0.1", "::1"}
    ):
        raise RuntimeError(
            "Unsafe test migration database configuration"
        )

else:
    raise RuntimeError("Unsupported migration environment")


target_metadata = Base.metadata


def run_migrations_offline():
    """Generate migration SQL without establishing a connection."""

    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Execute migrations against the selected database."""

    connectable = create_engine(
        database_url,
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:

        # Verify the actual connected database before test migrations.
        if environment == "test":
            database_name, database_user = connection.exec_driver_sql(
                "SELECT current_database(), current_user"
            ).one()

            if (
                database_name != "transorix_test_db"
                or database_user != "transorix_test_migrator"
            ):
                raise RuntimeError(
                    "Unsafe test migration connection"
                )

            # End the verification transaction before migrations begin.
            connection.rollback()

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()