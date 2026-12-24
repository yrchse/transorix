-- Establish restricted application privileges within the test database.
-- Execute after applying Alembic migrations.

BEGIN;


-- Prevent accidental execution against the development database.
DO $$
BEGIN
    IF current_database() <> 'transorix_test_db' THEN
        RAISE EXCEPTION
            'Unsafe database: transorix_test_db required';
    END IF;
END;
$$;


-- Permit application-level retrieval of business records.
GRANT SELECT ON TABLE
    public.users,
    public.products,
    public.inventory,
    public.inventory_movements,
    public.orders,
    public.order_items,
    public.payments,
    public.idempotency_keys
TO transorix_test_app;


-- User registration permissions.
GRANT INSERT (email, password_hash)
ON public.users
TO transorix_test_app;


-- Product catalog creation and modification permissions.
GRANT INSERT (sku, name, price)
ON public.products
TO transorix_test_app;

GRANT UPDATE (name, price, is_active, updated_at)
ON public.products
TO transorix_test_app;


-- Inventory initialization and stock management permissions.
GRANT INSERT (product_id)
ON public.inventory
TO transorix_test_app;

GRANT UPDATE
ON public.inventory
TO transorix_test_app;


-- Inventory movement audit permissions.
GRANT INSERT (
    product_id,
    actor_user_id,
    movement_type,
    quantity_delta
)
ON public.inventory_movements
TO transorix_test_app;


-- Order creation and lifecycle management permissions.
GRANT INSERT (user_id, total_amount)
ON public.orders
TO transorix_test_app;

GRANT UPDATE (status, updated_at)
ON public.orders
TO transorix_test_app;


-- Order item persistence permissions.
GRANT INSERT (
    order_id,
    product_id,
    quantity,
    unit_price
)
ON public.order_items
TO transorix_test_app;


-- Payment persistence permissions.
GRANT INSERT (
    order_id,
    payment_reference,
    amount,
    status
)
ON public.payments
TO transorix_test_app;


-- Idempotency claim creation and completion permissions.
GRANT INSERT (
    user_id,
    operation,
    key,
    request_hash
)
ON public.idempotency_keys
TO transorix_test_app;

GRANT UPDATE (
    status,
    response_status_code,
    response_body
)
ON public.idempotency_keys
TO transorix_test_app;


-- Permit database-generated primary key allocation.
GRANT USAGE ON SEQUENCE
    public.users_id_seq,
    public.products_id_seq,
    public.inventory_movements_id_seq,
    public.orders_id_seq,
    public.order_items_id_seq,
    public.payments_id_seq,
    public.idempotency_keys_id_seq
TO transorix_test_app;


COMMIT;