"""Verify catalog management, authorization, and product validation."""

# Compare monetary values using precise decimal arithmetic.
from decimal import Decimal

# Execute parameterized validation and authorization tests.
import pytest

# Verify associated inventory records directly in PostgreSQL.
from sqlalchemy import text


def test_retrieve_product(client, sample_data):
    """Verify retrieval of an existing active product."""

    product_id = sample_data["products"]["TEST-001"]

    response = client.get(f"/products/{product_id}")

    assert response.status_code == 200
    assert response.json()["id"] == product_id
    assert response.json()["sku"] == "TEST-001"
    assert Decimal(response.json()["price"]) == Decimal("100.00")


def test_retrieve_missing_product(client):
    """Return a not-found response for a nonexistent product."""

    response = client.get("/products/999999")

    assert response.status_code == 404


def test_admin_product_creation(
    client, auth_headers, test_engine
):
    """Verify administrator product creation and inventory initialization."""

    response = client.post(
        "/products",
        headers=auth_headers("admin@example.com"),
        json={
            "sku": "TEST-003",
            "name": "Test Product C",
            "price": "450.00",
        },
    )

    assert response.status_code == 201

    product = response.json()

    assert product["sku"] == "TEST-003"
    assert product["is_active"] is True
    assert Decimal(product["price"]) == Decimal("450.00")

    # Verify that the corresponding inventory record was created.
    with test_engine.connect() as connection:
        inventory = connection.execute(
            text("""
                SELECT available_quantity, reserved_quantity
                FROM public.inventory
                WHERE product_id = :product_id
            """),
            {"product_id": product["id"]},
        ).one()

    assert tuple(inventory) == (0, 0)


def test_duplicate_sku(client, auth_headers):
    """Prevent creation of multiple products with the same SKU."""

    response = client.post(
        "/products",
        headers=auth_headers("admin@example.com"),
        json={
            "sku": "TEST-001",
            "name": "Duplicate Product",
            "price": "200.00",
        },
    )

    assert response.status_code == 409

    # Verify that the catalog still contains only the original products.
    products = client.get("/products")

    assert products.status_code == 200
    assert len(products.json()) == 2


def test_admin_product_update(client, sample_data, auth_headers):
    """Verify that administrators can modify product information."""

    product_id = sample_data["products"]["TEST-001"]

    response = client.patch(
        f"/products/{product_id}",
        headers=auth_headers("admin@example.com"),
        json={
            "name": "Updated Test Product",
            "price": "175.50",
        },
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Test Product"

    assert Decimal(
        response.json()["price"]
    ) == Decimal("175.50")

    # Retrieve the product again to verify persistence.
    persisted = client.get(f"/products/{product_id}")

    assert persisted.status_code == 200
    assert persisted.json()["name"] == "Updated Test Product"
    assert Decimal(persisted.json()["price"]) == Decimal("175.50")


def test_customer_product_creation(client, auth_headers):
    """Prevent customers from creating catalog products."""

    response = client.post(
        "/products",
        headers=auth_headers("customer1@example.com"),
        json={
            "sku": "UNAUTHORIZED-001",
            "name": "Unauthorized Product",
            "price": "100.00",
        },
    )

    assert response.status_code == 403


def test_customer_product_update(
    client, sample_data, auth_headers
):
    """Prevent customers from modifying product information."""

    product_id = sample_data["products"]["TEST-001"]

    response = client.patch(
        f"/products/{product_id}",
        headers=auth_headers("customer1@example.com"),
        json={"price": "1.00"},
    )

    assert response.status_code == 403

    # Verify that the original product price remains unchanged.
    product = client.get(f"/products/{product_id}")

    assert product.status_code == 200
    assert Decimal(product.json()["price"]) == Decimal("100.00")


def test_product_deactivation(
    client, sample_data, auth_headers
):
    """Exclude deactivated products from the public catalog."""

    product_id = sample_data["products"]["TEST-001"]

    response = client.patch(
        f"/products/{product_id}",
        headers=auth_headers("admin@example.com"),
        json={"is_active": False},
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False

    # Verify that the inactive product is no longer publicly retrievable.
    assert client.get(
        f"/products/{product_id}"
    ).status_code == 404

    catalog_response = client.get("/products")

    assert catalog_response.status_code == 200

    product_ids = {
        product["id"]
        for product in catalog_response.json()
    }

    assert product_id not in product_ids


def test_update_missing_product(client, auth_headers):
    """Reject modifications to nonexistent products."""

    response = client.patch(
        "/products/999999",
        headers=auth_headers("admin@example.com"),
        json={"price": "150.00"},
    )

    assert response.status_code == 404


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"name": None},
        {"sku": "MODIFIED-SKU"},
    ],
    ids=[
        "empty-payload",
        "null-field",
        "forbidden-sku-modification",
    ],
)
def test_invalid_product_update(
    client, sample_data, auth_headers, payload
):
    """Reject invalid or unauthorized product update fields."""

    product_id = sample_data["products"]["TEST-001"]

    response = client.patch(
        f"/products/{product_id}",
        headers=auth_headers("admin@example.com"),
        json=payload,
    )

    assert response.status_code == 422