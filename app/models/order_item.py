"""
Defines the order-item ORM model.

Associates products with orders and preserves quantities
and purchase-time unit prices.
"""

# Provides exact monetary values for purchase-time prices.
from decimal import Decimal

# SQLAlchemy column types and relational integrity constraints.
from sqlalchemy import (
    Numeric,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

# Shared declarative base for order-item metadata registration.
from app.db.base import Base

class OrderItem(Base):
    """Represents an individual product within a customer order."""

    __tablename__ = "order_items"

    # Prevent invalid quantities, prices, and duplicate product entries.
    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="ck_order_items_positive_quantity",
        ),
        CheckConstraint(
            "unit_price > 0",
            name="ck_order_items_positive_price",
        ),
        UniqueConstraint(
            "order_id",
            "product_id",
            name="uq_order_items_order_product",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Associate the item with its parent order.
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id"),
        nullable=False,
    )

    # Identify the purchased product.
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
    )

    # Record the number of purchased units.
    quantity: Mapped[int] = mapped_column(
        nullable=False,
    )

    # Preserve the product price at the time of purchase.
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )