"""Coordinate transactional order creation and inventory reservation."""

# Maintain exact precision when calculating order totals.
from decimal import Decimal

# Provides the session used across the complete transaction.
from sqlalchemy.orm import Session

# Retrieve active products and their current prices.
from app.repositories.product import get_product_by_id

# Atomically reserve inventory for requested products.
from app.repositories.inventory import reserve_inventory

# Persist orders and their associated purchase lines.
from app.repositories.order import create_order, create_order_item

# Provides validated order requests and response contracts.
from app.schemas.order import (
    OrderCreateRequest,
    OrderResponse,
    OrderItemResponse,
)

class ProductUnavailableError(Exception):
    """Indicate that a requested product does not exist or is inactive."""


class InsufficientInventoryError(Exception):
    """Indicate that requested inventory cannot be reserved."""

def place_order(
    db: Session,
    user_id: int,
    data: OrderCreateRequest,
) -> OrderResponse:
    """Create an order and reserve its inventory within one transaction."""

    try:
        total_amount = Decimal("0.00")
        purchase_items = []

        # Process products in a deterministic order to reduce deadlock risk.
        sorted_items = sorted(
            data.items,
            key=lambda item: item.product_id,
        )

        # Validate products and calculate the total using database prices.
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

        # Persist the order and its individual purchase lines.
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

        # Flush pending purchase lines to obtain generated identifiers.
        db.flush()

        # Construct the response before completing the transaction.
        response = OrderResponse(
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

        # Commit inventory reservations and order records together.
        db.commit()

        return response

    except Exception:
        # Revert every operation if any part of the transaction fails.
        db.rollback()
        raise

