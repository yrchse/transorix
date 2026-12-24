"""Verify transactional correctness under concurrent API requests."""

# Execute requests concurrently and synchronize database operations.
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, Lock
import re

# Provide test classification and independent HTTP clients.
import pytest
from fastapi.testclient import TestClient

# Synchronize SQL execution and verify persisted database records.
from sqlalchemy import event, text


# Classify all tests in this module as concurrency tests.
pytestmark = pytest.mark.concurrency


def run_concurrent_requests(app, engine, sql_pattern, requests):
    """Execute concurrent requests at a selected database operation."""

    reached_barrier = Event()

    barrier = Barrier(
        len(requests),
        action=reached_barrier.set,
        timeout=15,
    )

    synchronized_connections = set()
    connection_lock = Lock()

    # Synchronize each connection before its first matching SQL operation.
    def synchronize_sql(
        conn, cursor, statement, parameters, context, executemany
    ):
        normalized_statement = statement.replace('"', "")

        if re.search(
            sql_pattern,
            normalized_statement,
            re.IGNORECASE,
        ):
            with connection_lock:
                if conn in synchronized_connections:
                    return

                synchronized_connections.add(conn)

            barrier.wait()

    # Execute each request using an independent HTTP client.
    def execute_request(request):
        path, headers, payload = request

        with TestClient(app) as worker_client:
            return worker_client.post(
                path,
                headers=headers,
                json=payload,
            )

    event.listen(
        engine,
        "before_cursor_execute",
        synchronize_sql,
    )

    try:
        with ThreadPoolExecutor(
            max_workers=len(requests)
        ) as executor:

            futures = [
                executor.submit(execute_request, request)
                for request in requests
            ]

            responses = [
                future.result(timeout=30)
                for future in futures
            ]

        # Ensure the intended synchronization point was reached.
        assert reached_barrier.is_set()

        return responses

    finally:
        # Remove the event listener to avoid affecting subsequent tests.
        event.remove(
            engine,
            "before_cursor_execute",
            synchronize_sql,
        )


def get_inventory_state(test_engine, product_id):
    """Retrieve persisted available and reserved inventory quantities."""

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
    """Count persisted records in an approved application table."""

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


# ---------------------------------------------------------
# Test 1: Concurrent order reservation
# ---------------------------------------------------------

def test_concurrent_order_reservation(
    test_application, sample_data, auth_headers, test_engine
):
    """Prevent overselling when customers compete for limited inventory."""

    product_id = sample_data["products"]["TEST-001"]

    requests = [
        (
            "/orders",
            {
                **auth_headers("customer1@example.com"),
                "Idempotency-Key": "concurrent-order-1",
            },
            {
                "items": [
                    {"product_id": product_id, "quantity": 80}
                ]
            },
        ),
        (
            "/orders",
            {
                **auth_headers("customer2@example.com"),
                "Idempotency-Key": "concurrent-order-2",
            },
            {
                "items": [
                    {"product_id": product_id, "quantity": 80}
                ]
            },
        ),
    ]

    responses = run_concurrent_requests(
        test_application,
        test_engine,
        r"\bUPDATE\s+(?:public\.)?inventory\b",
        requests,
    )

    assert sorted(
        response.status_code for response in responses
    ) == [201, 409]

    assert get_inventory_state(
        test_engine, product_id
    ) == (20, 80)

    assert count_records(test_engine, "orders") == 1
    assert count_records(test_engine, "order_items") == 1


# ---------------------------------------------------------
# Test 2: Concurrent duplicate order
# ---------------------------------------------------------

def test_concurrent_duplicate_order(
    test_application, sample_data, auth_headers, test_engine
):
    """Ensure simultaneous duplicate requests create only one order."""

    product_id = sample_data["products"]["TEST-001"]

    headers = {
        **auth_headers("customer1@example.com"),
        "Idempotency-Key": "concurrent-duplicate",
    }

    payload = {
        "items": [
            {"product_id": product_id, "quantity": 5}
        ]
    }

    requests = [
        ("/orders", headers, payload),
        ("/orders", headers, payload),
    ]

    responses = run_concurrent_requests(
        test_application,
        test_engine,
        r"\bINSERT\s+INTO\s+(?:public\.)?idempotency_keys\b",
        requests,
    )

    first, second = responses

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json() == second.json()

    assert get_inventory_state(
        test_engine, product_id
    ) == (95, 5)

    assert count_records(test_engine, "orders") == 1
    assert count_records(test_engine, "order_items") == 1
    assert count_records(test_engine, "idempotency_keys") == 1


# ---------------------------------------------------------
# Test 3: Concurrent inventory restocking
# ---------------------------------------------------------

def test_concurrent_restock(
    test_application, sample_data, auth_headers, test_engine
):
    """Prevent lost inventory updates during simultaneous restocking."""

    product_id = sample_data["products"]["TEST-001"]

    headers = auth_headers("admin@example.com")

    requests = [
        (
            f"/inventory/{product_id}/restock",
            {
                **headers,
                "Idempotency-Key": "concurrent-restock-1",
            },
            {"quantity": 20},
        ),
        (
            f"/inventory/{product_id}/restock",
            {
                **headers,
                "Idempotency-Key": "concurrent-restock-2",
            },
            {"quantity": 30},
        ),
    ]

    responses = run_concurrent_requests(
        test_application,
        test_engine,
        r"\bUPDATE\s+(?:public\.)?inventory\b",
        requests,
    )

    assert all(
        response.status_code == 200
        for response in responses
    )

    assert get_inventory_state(
        test_engine, product_id
    ) == (150, 0)

    assert count_records(
        test_engine, "inventory_movements"
    ) == 2

    assert count_records(
        test_engine, "idempotency_keys"
    ) == 2


# ---------------------------------------------------------
# Test 4: Concurrent payment processing
# ---------------------------------------------------------

def test_concurrent_payment_processing(
    client,
    test_application,
    sample_data,
    auth_headers,
    test_engine,
):
    """Prevent multiple concurrent payments for the same order."""

    product_id = sample_data["products"]["TEST-001"]
    headers = auth_headers("customer1@example.com")

    # Create an order before initiating concurrent payments.
    order = client.post(
        "/orders",
        headers={
            **headers,
            "Idempotency-Key": "concurrent-payment-order",
        },
        json={
            "items": [
                {"product_id": product_id, "quantity": 5}
            ]
        },
    )

    assert order.status_code == 201

    order_id = order.json()["id"]

    requests = [
        (
            f"/orders/{order_id}/payment",
            {
                **headers,
                "Idempotency-Key": "concurrent-payment-1",
            },
            {"outcome": "succeeded"},
        ),
        (
            f"/orders/{order_id}/payment",
            {
                **headers,
                "Idempotency-Key": "concurrent-payment-2",
            },
            {"outcome": "succeeded"},
        ),
    ]

    responses = run_concurrent_requests(
        test_application,
        test_engine,
        r"\bFROM\s+(?:public\.)?orders\b[\s\S]*\bFOR\s+UPDATE\b",
        requests,
    )

    assert sorted(
        response.status_code for response in responses
    ) == [201, 409]

    assert get_inventory_state(
        test_engine, product_id
    ) == (95, 0)

    assert count_records(test_engine, "payments") == 1

    # Verify that the order reached its expected terminal state.
    with test_engine.connect() as connection:
        order_status = connection.execute(
            text("""
                SELECT status
                FROM public.orders
                WHERE id = :order_id
            """),
            {"order_id": order_id},
        ).scalar_one()

    assert order_status == "confirmed"


# ---------------------------------------------------------
# Test 5: Concurrent multi-product orders
# ---------------------------------------------------------

def test_concurrent_multi_product_orders(
    test_application,
    sample_data,
    auth_headers,
    test_engine,
):
    """Verify concurrent orders containing reversed product sequences."""

    first_id = sample_data["products"]["TEST-001"]
    second_id = sample_data["products"]["TEST-002"]

    requests = [
        (
            "/orders",
            {
                **auth_headers("customer1@example.com"),
                "Idempotency-Key": "multi-product-order-1",
            },
            {
                "items": [
                    {"product_id": first_id, "quantity": 40},
                    {"product_id": second_id, "quantity": 40},
                ]
            },
        ),
        (
            "/orders",
            {
                **auth_headers("customer2@example.com"),
                "Idempotency-Key": "multi-product-order-2",
            },
            {
                "items": [
                    {"product_id": second_id, "quantity": 40},
                    {"product_id": first_id, "quantity": 40},
                ]
            },
        ),
    ]

    responses = run_concurrent_requests(
        test_application,
        test_engine,
        r"\bUPDATE\s+(?:public\.)?inventory\b",
        requests,
    )

    assert all(
        response.status_code == 201
        for response in responses
    )

    assert get_inventory_state(
        test_engine, first_id
    ) == (20, 80)

    assert get_inventory_state(
        test_engine, second_id
    ) == (20, 80)

    assert count_records(test_engine, "orders") == 2
    assert count_records(test_engine, "order_items") == 4


# ---------------------------------------------------------
# Test 6: Concurrent idempotency conflict
# ---------------------------------------------------------

def test_concurrent_idempotency_conflict(
    test_application,
    sample_data,
    auth_headers,
    test_engine,
):
    """Reject competing payloads using the same idempotency key."""

    product_id = sample_data["products"]["TEST-001"]

    headers = {
        **auth_headers("customer1@example.com"),
        "Idempotency-Key": "concurrent-conflict",
    }

    requests = [
        (
            "/orders",
            headers,
            {
                "items": [
                    {"product_id": product_id, "quantity": 5}
                ]
            },
        ),
        (
            "/orders",
            headers,
            {
                "items": [
                    {"product_id": product_id, "quantity": 10}
                ]
            },
        ),
    ]

    responses = run_concurrent_requests(
        test_application,
        test_engine,
        r"\bINSERT\s+INTO\s+(?:public\.)?idempotency_keys\b",
        requests,
    )

    assert sorted(
        response.status_code for response in responses
    ) == [201, 409]

    # Identify the request that successfully claimed the key.
    successful_quantity = (
        5 if responses[0].status_code == 201 else 10
    )

    assert get_inventory_state(
        test_engine, product_id
    ) == (
        100 - successful_quantity,
        successful_quantity,
    )

    assert count_records(test_engine, "orders") == 1
    assert count_records(test_engine, "order_items") == 1
    assert count_records(test_engine, "idempotency_keys") == 1