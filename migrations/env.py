from logging.config import fileConfig

from sqlalchemy import create_engine, pool
from alembic import context

from app.core.config import MigrationSettings
from app.db.base import Base

from app.models.product import Product
from app.models.inventory import Inventory
from app.models.user import User

# Register the inventory movement model for migration discovery.
from app.models.inventory_movement import InventoryMovement

# Register order and order-item models for Alembic schema discovery.
from app.models.order import Order
from app.models.order_item import OrderItem

from app.models.payment import Payment
from app.models.idempotency_key import IdempotencyKey

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


settings = MigrationSettings()

database_url = settings.migration_database_url.get_secret_value()


target_metadata = Base.metadata

def run_migrations_offline():
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    connectable = create_engine(
        database_url,
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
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