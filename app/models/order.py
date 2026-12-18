"""
Defines the order ORM model.

Stores customer ownership, order lifecycle state,
purchase amount, and transaction timestamps.
"""

# Standard library types for timestamps and exact monetary values.
from datetime import datetime
from decimal import Decimal

# SQLAlchemy types, integrity constraints, and ORM mapping utilities.
from sqlalchemy import (
    String,
    Numeric,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

# Shared declarative base for ORM registration and schema migrations.
from app.db.base import Base

class Order(Base):
    """Represents a customer's order and its lifecycle state."""

    __tablename__ = "orders"

    # Enforce valid lifecycle states and positive order amounts.
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending_payment', 'confirmed', 'cancelled')",
            name="ck_orders_valid_status",
        ),
        CheckConstraint(
            "total_amount > 0",
            name="ck_orders_positive_total",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Associate the order with its authenticated customer.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )

    # Initialize newly created orders as awaiting payment.
    status: Mapped[str] = mapped_column(
        String(30),
        server_default=text("'pending_payment'"),
        nullable=False,
    )

    # Preserve the total purchase amount independently of future price changes.
    total_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )

    # Track order creation and subsequent ORM-managed modifications.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )