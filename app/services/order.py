"""Coordinate order creation and inventory reservation."""

# Maintain exact precision when calculating order totals.
from decimal import Decimal

# Provides the shared transactional database session.
from sqlalchemy.orm import Session

# Retrieve active products and their current prices.
from app.repositories.product import get_product_by_id

# Atomically reserve inventory for requested products.
from app.repositories.inventory import reserve_inventory

# Persist orders and associated purchase lines.
from app.repositories.order import create_order, create_order_item

# Provides validated order requests and response contracts.
from app.schemas.order import (
    OrderCreateRequest,
    OrderResponse,
    OrderItemResponse,
)


class ProductUnavailableError(Exception):
    """Indicate that a requested product is unavailable."""


class InsufficientInventoryError(Exception):
    """Indicate that requested inventory cannot be reserved."""


def place_order(
    db: Session,
    user_id: int,
    data: OrderCreateRequest,
) -> OrderResponse:
    """Create an order within a caller-managed transaction."""

    total_amount = Decimal("0.00")
    purchase_items = []

    # Process products consistently to reduce deadlock risk.
    sorted_items = sorted(
        data.items,
        key=lambda item: item.product_id,
    )

    # Retrieve products and calculate prices from database values.
    for item in sorted_items:
        product = get_product_by_id(db, item.product_id)

        if product is None:
            raise ProductUnavailableError(
                f"Product {item.product_id} is unavailable"
            )

        unit_price = product.price
        total_amount += unit_price * item.quantity

        purchase_items.append(
            (item.product_id, item.quantity, unit_price)
        )

    # Reserve inventory for every requested product.
    for product_id, quantity, unit_price in purchase_items:
        if not reserve_inventory(db, product_id, quantity):
            raise InsufficientInventoryError(
                f"Cannot reserve inventory for product {product_id}"
            )

    # Persist the order and its associated purchase lines.
    order = create_order(db, user_id, total_amount)

    order_items = []

    for product_id, quantity, unit_price in purchase_items:
        order_item = create_order_item(
            db,
            order.id,
            product_id,
            quantity,
            unit_price,
        )

        order_items.append(order_item)

    # Obtain database-generated identifiers before response construction.
    db.flush()

    # Return the response without independently committing the transaction.
    return OrderResponse(
        id=order.id,
        user_id=order.user_id,
        status=order.status,
        total_amount=order.total_amount,
        created_at=order.created_at,
        updated_at=order.updated_at,
        items=[
            OrderItemResponse.model_validate(item)
            for item in order_items
        ],
    )