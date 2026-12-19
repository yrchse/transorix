"""Provide database operations for orders and their purchase lines."""

# Maintain precision when processing monetary values.
from decimal import Decimal

# Provides the database session for persistence operations.
from sqlalchemy.orm import Session

from sqlalchemy import select

# Provides the ORM models for order and purchase-line persistence.
from app.models.order import Order
from app.models.order_item import OrderItem


def create_order(
    db: Session,
    user_id: int,
    total_amount: Decimal,
) -> Order:
    """Persist an order and obtain its generated identifier."""

    order = Order(
        user_id=user_id,
        total_amount=total_amount,
    )

    db.add(order)
    db.flush()
    db.refresh(order)

    return order


def create_order_item(
    db: Session,
    order_id: int,
    product_id: int,
    quantity: int,
    unit_price: Decimal,
) -> OrderItem:
    """Stage an individual purchase line for persistence."""

    order_item = OrderItem(
        order_id=order_id,
        product_id=product_id,
        quantity=quantity,
        unit_price=unit_price,
    )

    db.add(order_item)

    return order_item

def get_order_for_payment(
    db: Session,
    order_id: int,
    user_id: int,
) -> Order | None:
    """Retrieve and lock an order belonging to the authenticated customer."""

    statement = (
        select(Order)
        .where(
            Order.id == order_id,
            Order.user_id == user_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )

    return db.scalars(statement).one_or_none()

def get_order_items(
    db: Session,
    order_id: int,
) -> list[OrderItem]:
    """Retrieve purchase lines in deterministic product order."""

    statement = (
        select(OrderItem)
        .where(OrderItem.order_id == order_id)
        .order_by(OrderItem.product_id)
    )

    return list(db.scalars(statement).all())


def update_order_status(
    db: Session,
    order: Order,
    status: str,
) -> None:
    """Update the lifecycle state of an existing order."""

    order.status = status

    db.flush()