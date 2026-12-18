"""
Defines the inventory movement ORM model.

Maintains an audit trail of inventory changes by recording
the affected product, responsible user, movement type,
quantity change, and creation timestamp.
"""

# Standard library for timestamp representation.
from datetime import datetime

# SQLAlchemy types, integrity constraints, and ORM mapping utilities.
from sqlalchemy import (
    String,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

# Shared declarative base for ORM registration and Alembic migrations.
from app.db.base import Base


class InventoryMovement(Base):
    """Represents an individual inventory movement record."""

    __tablename__ = "inventory_movements"

    # Enforce supported movement types and positive restock quantities.
    __table_args__ = (
        CheckConstraint(
            "movement_type IN ('restock')",
            name="ck_inventory_movements_valid_type",
        ),
        CheckConstraint(
            "quantity_delta > 0",
            name="ck_inventory_movements_positive_delta",
        ),
    )

    # Unique movement identifier.
    id: Mapped[int] = mapped_column(primary_key=True)

    # Identify the affected product and support indexed history retrieval.
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id"),
        nullable=False,
        index=True,
    )

    # Identify the user responsible for the inventory operation.
    actor_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    # Record the movement category and associated quantity change.
    movement_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    quantity_delta: Mapped[int] = mapped_column(
        nullable=False,
    )

    # Record the database-generated timestamp of the movement.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )