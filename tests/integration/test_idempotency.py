"""Verify idempotent execution and duplicate transaction prevention."""

# Verify transaction results directly against PostgreSQL.
from sqlalchemy import text


def create_order(client, headers, key, product_id, quantity):
    """Submit an order with a specified idempotency key."""

    return client.post(
        "/orders",
        headers={
            **headers,
            "Idempotency-Key": key,
        },
        json={
            "items": [
                {
                    "product_id": product_id,
                    "quantity": quantity,
                }
            ]
        },
    )


def get_stock(test_engine, product_id):
    """Retrieve available and reserved inventory quantities."""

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


def test_duplicate_order(
    client, sample_data, auth_headers, test_engine
):
    """Ensure repeated order requests execute only once."""

    product_id = sample_data["products"]["TEST-001"]
    headers = auth_headers("customer1@example.com")

    first = create_order(
        client, headers, "duplicate-order", product_id, 5
    )

    second = create_order(
        client, headers, "duplicate-order", product_id, 5
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json() == second.json()

    assert get_stock(test_engine, product_id) == (95, 5)

    # Verify that only one order was persisted.
    with test_engine.connect() as connection:
        count = connection.execute(
            text("SELECT COUNT(*) FROM public.orders")
        ).scalar_one()

    assert count == 1


def test_idempotency_conflict(
    client, sample_data, auth_headers, test_engine
):
    """Reject reuse of a key with a different request payload."""

    product_id = sample_data["products"]["TEST-001"]
    headers = auth_headers("customer1@example.com")

    first = create_order(
        client, headers, "conflicting-order", product_id, 5
    )

    second = create_order(
        client, headers, "conflicting-order", product_id, 10
    )

    assert first.status_code == 201
    assert second.status_code == 409

    assert get_stock(test_engine, product_id) == (95, 5)


def test_user_scoped_idempotency(
    client, sample_data, auth_headers, test_engine
):
    """Allow different customers to use the same idempotency key."""

    product_id = sample_data["products"]["TEST-001"]

    customer_one = auth_headers("customer1@example.com")
    customer_two = auth_headers("customer2@example.com")

    first = create_order(
        client, customer_one, "shared-key", product_id, 5
    )

    second = create_order(
        client, customer_two, "shared-key", product_id, 5
    )

    assert first.status_code == 201
    assert second.status_code == 201

    assert first.json()["id"] != second.json()["id"]

    assert get_stock(test_engine, product_id) == (90, 10)


def test_duplicate_payment(
    client, sample_data, auth_headers, test_engine
):
    """Ensure repeated payment requests persist only one payment."""

    product_id = sample_data["products"]["TEST-001"]
    headers = auth_headers("customer1@example.com")

    order = create_order(
        client, headers, "payment-order", product_id, 5
    )

    assert order.status_code == 201

    order_id = order.json()["id"]

    payment_headers = {
        **headers,
        "Idempotency-Key": "payment-order",
    }

    first = client.post(
        f"/orders/{order_id}/payment",
        headers=payment_headers,
        json={"outcome": "succeeded"},
    )

    second = client.post(
        f"/orders/{order_id}/payment",
        headers=payment_headers,
        json={"outcome": "succeeded"},
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json() == second.json()

    assert get_stock(test_engine, product_id) == (95, 0)

    with test_engine.connect() as connection:
        count = connection.execute(
            text("SELECT COUNT(*) FROM public.payments")
        ).scalar_one()

    assert count == 1


def test_duplicate_restock(
    client, sample_data, auth_headers, test_engine
):
    """Prevent duplicate inventory increments from repeated requests."""

    product_id = sample_data["products"]["TEST-001"]

    headers = {
        **auth_headers("admin@example.com"),
        "Idempotency-Key": "duplicate-restock",
    }

    first = client.post(
        f"/inventory/{product_id}/restock",
        headers=headers,
        json={"quantity": 20},
    )

    second = client.post(
        f"/inventory/{product_id}/restock",
        headers=headers,
        json={"quantity": 20},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json() == second.json()

    assert get_stock(test_engine, product_id) == (120, 0)

    with test_engine.connect() as connection:
        count = connection.execute(
            text("SELECT COUNT(*) FROM public.inventory_movements")
        ).scalar_one()

    assert count == 1


def test_failed_operation_retry(
    client, sample_data, auth_headers, test_engine
):
    """Allow key reuse after the original transaction rolls back."""

    product_id = sample_data["products"]["TEST-001"]
    headers = auth_headers("customer1@example.com")

    failed = create_order(
        client, headers, "retry-order", product_id, 150
    )

    assert failed.status_code == 409
    assert get_stock(test_engine, product_id) == (100, 0)

    successful = create_order(
        client, headers, "retry-order", product_id, 5
    )

    assert successful.status_code == 201
    assert get_stock(test_engine, product_id) == (95, 5)