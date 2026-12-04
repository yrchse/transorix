from decimal import Decimal

from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from app.core.config import MigrationSettings


PRODUCTS = [
    ("PRD-001", "Keyboard", "1500.00", 500),
    ("PRD-002", "Mouse", "800.00", 800),
    ("PRD-003", "Monitor", "9500.00", 600),
    ("PRD-004", "Laptop", "55000.00", 500),
    ("PRD-005", "Headphones", "2500.00", 750),
    ("PRD-006", "Webcam", "3000.00", 650),
    ("PRD-007", "SSD", "4500.00", 900),
    ("PRD-008", "USB Hub", "1200.00", 1000),
    ("PRD-009", "Microphone", "3500.00", 550),
    ("PRD-010", "Power Bank", "2000.00", 850),
]

def seed_data():
    settings = MigrationSettings()

    engine = create_engine(
        settings.migration_database_url.get_secret_value(),
        poolclass=NullPool,
    )

    try:
        if (
            engine.url.host not in ("localhost", "127.0.0.1", "::1")
            or engine.url.database != "transorix_db"
        ):
            raise RuntimeError(
                "Seeding is restricted to the local development database."
            )
        with engine.begin() as connection:

            for sku, name, price, quantity in PRODUCTS:

                connection.execute(
                    text("""
                        INSERT INTO products (sku, name, price)
                        VALUES (:sku, :name, :price)
                        ON CONFLICT (sku) DO NOTHING
                    """),
                    {
                        "sku": sku,
                        "name": name,
                        "price": Decimal(price),
                    },
                )

                connection.execute(
                    text("""
                        INSERT INTO inventory
                            (product_id, available_quantity)
                        SELECT id, :quantity
                        FROM products
                        WHERE sku = :sku
                        ON CONFLICT (product_id) DO NOTHING
                    """),
                    {
                        "sku": sku,
                        "quantity": quantity,
                    },
                )
                print("Data seeding completed successfully.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    seed_data()