"""Provide isolated database connections and reusable API testing fixtures."""

# Generate an independent secret for test authentication.
from secrets import token_urlsafe

# Provide fixture management and HTTP request simulation.
import pytest
from fastapi.testclient import TestClient

# Manage database connections, sessions, and SQL execution.
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

# Load credentials exclusively intended for the test database.
from app.core.config import TestDatabaseSettings


def create_test_engine(database_url: str, expected_role: str):
    """Create and verify a connection to the isolated test database."""

    url = make_url(database_url)

    if (
        url.database != "transorix_test_db"
        or url.username != expected_role
        or url.host not in {"localhost", "127.0.0.1"}
    ):
        raise RuntimeError("Unsafe test database configuration")

    engine = create_engine(database_url, pool_pre_ping=True)

    try:
        with engine.connect() as connection:
            identity = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()

            if tuple(identity) != ("transorix_test_db", expected_role):
                raise RuntimeError("Unexpected database connection")

    except Exception:
        engine.dispose()
        raise

    return engine


@pytest.fixture(scope="session")
def test_settings():
    """Load test-specific database settings."""

    return TestDatabaseSettings()


@pytest.fixture(scope="session")
def test_engine(test_settings):
    """Provide the restricted application database engine."""

    engine = create_test_engine(
        test_settings.test_database_url.get_secret_value(),
        "transorix_test_app",
    )

    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture(scope="session")
def migration_engine(test_settings):
    """Provide privileged access for test database preparation."""

    engine = create_test_engine(
        test_settings.test_migration_database_url.get_secret_value(),
        "transorix_test_migrator",
    )

    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def clean_database(migration_engine):
    """Remove test records before and after each database-dependent test."""

    def reset_database():
        with migration_engine.begin() as connection:
            identity = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()

            if tuple(identity) != (
                "transorix_test_db",
                "transorix_test_migrator",
            ):
                raise RuntimeError("Unsafe database cleanup operation")

            connection.execute(
                text("""
                    TRUNCATE TABLE
                        public.idempotency_keys,
                        public.payments,
                        public.order_items,
                        public.orders,
                        public.inventory_movements,
                        public.inventory,
                        public.products,
                        public.users
                    RESTART IDENTITY
                """)
            )

    reset_database()

    try:
        yield
    finally:
        reset_database()


@pytest.fixture(scope="session")
def test_application(test_settings, test_engine):
    """Initialize FastAPI with isolated runtime settings."""

    with pytest.MonkeyPatch.context() as environment:
        environment.setenv(
            "DATABASE_URL",
            test_settings.test_database_url.get_secret_value(),
        )

        environment.setenv("JWT_SECRET_KEY", token_urlsafe(48))

        from app.main import app

        yield app


@pytest.fixture
def client(test_application, test_engine, clean_database):
    """Provide an API client using independent test database sessions."""

    from app.db.session import get_db

    TestSessionLocal = sessionmaker(bind=test_engine)

    def override_get_db():
        with TestSessionLocal() as db:
            yield db

    test_application.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(test_application) as test_client:
            yield test_client

    finally:
        test_application.dependency_overrides.pop(get_db, None)



@pytest.fixture
def sample_data(migration_engine, clean_database, test_application):
    """Prepare reusable users, products, and inventory for integration tests."""

    # Reuse the application's existing password hashing implementation.
    from app.core.security import hash_password

    password = token_urlsafe(24)
    password_hash = hash_password(password)

    with migration_engine.begin() as connection:

        # Create administrative and customer accounts.
        users = connection.execute(
            text("""
                INSERT INTO public.users
                    (email, password_hash, role)
                VALUES
                    ('admin@example.com', :password_hash, 'admin'),
                    ('customer1@example.com', :password_hash, 'customer'),
                    ('customer2@example.com', :password_hash, 'customer')
                RETURNING id, email
            """),
            {"password_hash": password_hash},
        ).mappings().all()

        # Create products with predictable prices.
        products = connection.execute(
            text("""
                INSERT INTO public.products
                    (sku, name, price)
                VALUES
                    ('TEST-001', 'Test Product A', 100.00),
                    ('TEST-002', 'Test Product B', 250.00)
                RETURNING id, sku
            """)
        ).mappings().all()

        # Initialize available inventory for each product.
        for product in products:
            connection.execute(
                text("""
                    INSERT INTO public.inventory
                        (product_id, available_quantity, reserved_quantity)
                    VALUES
                        (:product_id, 100, 0)
                """),
                {"product_id": product["id"]},
            )

    # Expose generated identifiers and credentials to individual tests.
    return {
        "password": password,
        "users": {
            user["email"]: user["id"]
            for user in users
        },
        "products": {
            product["sku"]: product["id"]
            for product in products
        },
    }

@pytest.fixture
def auth_headers(client, sample_data):
    """Generate authorization headers for authenticated test users."""

    def headers_for(email: str) -> dict[str, str]:
        response = client.post(
            "/auth/login",
            json={
                "email": email,
                "password": sample_data["password"],
            },
        )

        assert response.status_code == 200

        token = response.json()["access_token"]

        return {"Authorization": f"Bearer {token}"}

    return headers_for