"""Define the persistence model for payment transactions."""

# Standard types for timestamps, monetary values and payment references.
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

# SQLAlchemy column types and database integrity constraints.
from sqlalchemy import (
    String,
    Numeric,
    DateTime,
    ForeignKey,
    CheckConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

# Register the payment model in the shared database metadata.
from app.db.base import Base


class Payment(Base):
    """Store the payment transaction associated with an order."""

    __tablename__ = "payments"

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_payments_positive_amount",
        ),
        CheckConstraint(
            "status IN ('succeeded', 'failed')",
            name="ck_payments_valid_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Enforce a single payment record per order in V1.
    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id"),
        unique=True,
        nullable=False,
    )

    # Generate a globally unique payment reference.
    payment_reference: Mapped[UUID] = mapped_column(
        Uuid,
        default=uuid4,
        unique=True,
        nullable=False,
    )

    amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )