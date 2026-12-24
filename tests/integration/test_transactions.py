"""Verify order transactions, payment processing, and inventory consistency."""

# Compare monetary amounts without floating-point precision errors.
from decimal import Decimal

# Support parameterized tests for different payment outcomes.
import pytest

# Verify persisted PostgreSQL records directly.
from sqlalchemy import text


def get_inventory_state(test_engine, product_id):
    """Retrieve the current available and reserved inventory quantities."""

    with test_engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT available_quantity, reserved_quantity
                FROM public.inventory
                WHERE product_id = :product_id
            """),
            {"product_id": product_id},
        ).one()

    return tuple(result)


def test_order_creation(
    client, sample_data, auth_headers, test_engine
):
    """Verify order creation and atomic inventory reservation."""

    product_id = sample_data["products"]["TEST-001"]

    headers = {
        **auth_headers("customer1@example.com"),
        "Idempotency-Key": "test-order-001",
    }

    response = client.post(
        "/orders",
        headers=headers,
        json={
            "items": [
                {"product_id": product_id, "quantity": 5}
            ]
        },
    )

    assert response.status_code == 201

    order = response.json()

    assert order["status"] == "pending_payment"
    assert Decimal(order["total_amount"]) == Decimal("500.00")

    assert get_inventory_state(
        test_engine, product_id
    ) == (95, 5)


@pytest.mark.parametrize(
    "outcome, expected_status, expected_inventory",
    [
        ("succeeded", "confirmed", (95, 0)),
        ("failed", "cancelled", (100, 0)),
    ],
)
def test_payment_processing(
    client,
    sample_data,
    auth_headers,
    test_engine,
    outcome,
    expected_status,
    expected_inventory,
):
    """Verify successful and failed payment lifecycle transitions."""

    product_id = sample_data["products"]["TEST-001"]

    headers = auth_headers("customer1@example.com")

    # Create an order and reserve its inventory.
    order_response = client.post(
        "/orders",
        headers={
            **headers,
            "Idempotency-Key": "payment-test-order",
        },
        json={
            "items": [
                {"product_id": product_id, "quantity": 5}
            ]
        },
    )

    assert order_response.status_code == 201

    order_id = order_response.json()["id"]

    # Process the simulated payment outcome.
    payment_response = client.post(
        f"/orders/{order_id}/payment",
        headers={
            **headers,
            "Idempotency-Key": "payment-test-001",
        },
        json={"outcome": outcome},
    )

    assert payment_response.status_code == 201

    payment = payment_response.json()

    assert payment["payment_status"] == outcome
    assert payment["order_status"] == expected_status
    assert Decimal(payment["amount"]) == Decimal("500.00")

    # Verify that inventory reflects the payment outcome.
    assert get_inventory_state(
        test_engine, product_id
    ) == expected_inventory

    # Independently verify the persisted order status.
    with test_engine.connect() as connection:
        persisted_status = connection.execute(
            text("""
                SELECT status
                FROM public.orders
                WHERE id = :order_id
            """),
            {"order_id": order_id},
        ).scalar_one()

    assert persisted_status == expected_status


def test_insufficient_stock_rollback(
    client, sample_data, auth_headers, test_engine
):
    """Ensure an unsuccessful multi-product order leaves no partial changes."""

    first_id, second_id = sorted(
        sample_data["products"].values()
    )

    headers = {
        **auth_headers("customer1@example.com"),
        "Idempotency-Key": "rollback-test-001",
    }

    response = client.post(
        "/orders",
        headers=headers,
        json={
            "items": [
                {"product_id": first_id, "quantity": 5},
                {"product_id": second_id, "quantity": 150},
            ]
        },
    )

    assert response.status_code == 409

    # Neither inventory record should retain a reservation.
    assert get_inventory_state(
        test_engine, first_id
    ) == (100, 0)

    assert get_inventory_state(
        test_engine, second_id
    ) == (100, 0)

    # Verify that the failed transaction leaves no partial records.
    with test_engine.connect() as connection:
        for table in ("orders", "order_items", "idempotency_keys"):
            count = connection.execute(
                text(f"SELECT COUNT(*) FROM public.{table}")
            ).scalar_one()

            assert count == 0