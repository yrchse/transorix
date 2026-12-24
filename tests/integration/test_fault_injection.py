"""Verify transaction rollback and recovery after injected failures."""

# Identify SQL statements at selected transaction stages.
import re

# Provide parameterized tests and independent HTTP clients.
import pytest
from fastapi.testclient import TestClient

# Inject controlled exceptions and inspect database state.
from sqlalchemy import event, text


# Match the final idempotency update before transaction completion.
IDEMPOTENCY_COMPLETION = (
    r"\bUPDATE\s+(?:public\.)?idempotency_keys\b"
)


class InjectedFailure(RuntimeError):
    """Represent a controlled failure introduced during testing."""


def execute_with_fault(app, engine, path, headers, payload, sql_pattern):
    """Inject an exception after a selected SQL statement executes."""

    fault_triggered = False

    # Interrupt execution immediately after the matching SQL statement.
    def inject_failure(
        conn, cursor, statement, parameters, context, executemany
    ):
        nonlocal fault_triggered

        normalized_statement = statement.replace('"', "")

        if re.search(
            sql_pattern,
            normalized_statement,
            re.IGNORECASE,
        ):
            fault_triggered = True
            raise InjectedFailure("Simulated transaction failure")

    event.listen(
        engine,
        "after_cursor_execute",
        inject_failure,
    )

    try:
        # Return HTTP 500 responses instead of propagating server exceptions.
        with TestClient(
            app,
            raise_server_exceptions=False,
        ) as fault_client:

            response = fault_client.post(
                path,
                headers=headers,
                json=payload,
            )

        # Ensure the failure occurred at the intended execution point.
        assert fault_triggered
        assert response.status_code == 500

        return response

    finally:
        # Restore normal application execution for subsequent requests.
        event.remove(
            engine,
            "after_cursor_execute",
            inject_failure,
        )


def get_inventory_state(test_engine, product_id):
    """Retrieve the persisted inventory quantities."""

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


def count_records(test_engine, table_name):
    """Count records in an approved application table."""

    allowed_tables = {
        "orders",
        "order_items",
        "payments",
        "inventory_movements",
        "idempotency_keys",
    }

    if table_name not in allowed_tables:
        raise ValueError("Unsupported table name")

    with test_engine.connect() as connection:
        return connection.execute(
            text(f"SELECT COUNT(*) FROM public.{table_name}")
        ).scalar_one()


def get_order_status(test_engine, order_id):
    """Retrieve the persisted lifecycle status of an order."""

    with test_engine.connect() as connection:
        return connection.execute(
            text("""
                SELECT status
                FROM public.orders
                WHERE id = :order_id
            """),
            {"order_id": order_id},
        ).scalar_one()


# ---------------------------------------------------------
# Test 1 and 2: Order creation rollback and recovery
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "sql_pattern",
    [
        r"\bUPDATE\s+(?:public\.)?inventory\b",
        IDEMPOTENCY_COMPLETION,
    ],
    ids=["inventory-update", "idempotency-completion"],
)
def test_order_failure_recovery(
    client,
    test_application,
    sample_data,
    auth_headers,
    test_engine,
    sql_pattern,
):
    """Verify that order execution failures leave no partial transactions."""

    product_id = sample_data["products"]["TEST-001"]

    headers = {
        **auth_headers("customer1@example.com"),
        "Idempotency-Key": "fault-order-001",
    }

    payload = {
        "items": [
            {"product_id": product_id, "quantity": 5}
        ]
    }

    execute_with_fault(
        test_application,
        test_engine,
        "/orders",
        headers,
        payload,
        sql_pattern,
    )

    # Verify that all uncommitted changes were rolled back.
    assert get_inventory_state(
        test_engine, product_id
    ) == (100, 0)

    assert count_records(test_engine, "orders") == 0
    assert count_records(test_engine, "order_items") == 0
    assert count_records(test_engine, "idempotency_keys") == 0

    # Retry the original request using the same idempotency key.
    response = client.post(
        "/orders",
        headers=headers,
        json=payload,
    )

    assert response.status_code == 201

    assert get_inventory_state(
        test_engine, product_id
    ) == (95, 5)

    assert count_records(test_engine, "orders") == 1
    assert count_records(test_engine, "idempotency_keys") == 1


# ---------------------------------------------------------
# Test 3 and 4: Payment rollback and recovery
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "sql_pattern",
    [
        r"\bINSERT\s+INTO\s+(?:public\.)?payments\b",
        IDEMPOTENCY_COMPLETION,
    ],
    ids=["payment-insertion", "idempotency-completion"],
)
def test_payment_failure_recovery(
    client,
    test_application,
    sample_data,
    auth_headers,
    test_engine,
    sql_pattern,
):
    """Verify that payment failures preserve the original pending order."""

    product_id = sample_data["products"]["TEST-001"]
    headers = auth_headers("customer1@example.com")

    # Create an order before introducing the payment failure.
    order_response = client.post(
        "/orders",
        headers={
            **headers,
            "Idempotency-Key": "fault-payment-order",
        },
        json={
            "items": [
                {"product_id": product_id, "quantity": 5}
            ]
        },
    )

    assert order_response.status_code == 201

    order_id = order_response.json()["id"]

    payment_headers = {
        **headers,
        "Idempotency-Key": "fault-payment-001",
    }

    payment_path = f"/orders/{order_id}/payment"
    payload = {"outcome": "succeeded"}

    execute_with_fault(
        test_application,
        test_engine,
        payment_path,
        payment_headers,
        payload,
        sql_pattern,
    )

    # Preserve the original committed order and inventory reservation.
    assert get_order_status(
        test_engine, order_id
    ) == "pending_payment"

    assert get_inventory_state(
        test_engine, product_id
    ) == (95, 5)

    assert count_records(test_engine, "orders") == 1
    assert count_records(test_engine, "payments") == 0

    # Only the original order's idempotency record should remain.
    assert count_records(test_engine, "idempotency_keys") == 1

    # Retry the payment after removing the injected failure.
    response = client.post(
        payment_path,
        headers=payment_headers,
        json=payload,
    )

    assert response.status_code == 201

    assert get_order_status(
        test_engine, order_id
    ) == "confirmed"

    assert get_inventory_state(
        test_engine, product_id
    ) == (95, 0)

    assert count_records(test_engine, "payments") == 1
    assert count_records(test_engine, "idempotency_keys") == 2


# ---------------------------------------------------------
# Test 5 and 6: Inventory restocking rollback and recovery
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "sql_pattern",
    [
        r"\bINSERT\s+INTO\s+(?:public\.)?inventory_movements\b",
        IDEMPOTENCY_COMPLETION,
    ],
    ids=["movement-insertion", "idempotency-completion"],
)
def test_restock_failure_recovery(
    client,
    test_application,
    sample_data,
    auth_headers,
    test_engine,
    sql_pattern,
):
    """Verify atomic rollback of stock updates and inventory audit records."""

    product_id = sample_data["products"]["TEST-001"]

    headers = {
        **auth_headers("admin@example.com"),
        "Idempotency-Key": "fault-restock-001",
    }

    path = f"/inventory/{product_id}/restock"
    payload = {"quantity": 20}

    execute_with_fault(
        test_application,
        test_engine,
        path,
        headers,
        payload,
        sql_pattern,
    )

    # Verify that neither inventory nor audit history changed.
    assert get_inventory_state(
        test_engine, product_id
    ) == (100, 0)

    assert count_records(
        test_engine, "inventory_movements"
    ) == 0

    assert count_records(
        test_engine, "idempotency_keys"
    ) == 0

    # Retry the original restock operation.
    response = client.post(
        path,
        headers=headers,
        json=payload,
    )

    assert response.status_code == 200

    assert get_inventory_state(
        test_engine, product_id
    ) == (120, 0)

    assert count_records(
        test_engine, "inventory_movements"
    ) == 1

    assert count_records(
        test_engine, "idempotency_keys"
    ) == 1