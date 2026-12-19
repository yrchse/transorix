"""Provide database operations for payment persistence."""

# Maintain precise payment amounts.
from decimal import Decimal

# Provides the database session for persistence operations.
from sqlalchemy.orm import Session

# Provides the payment ORM model.
from app.models.payment import Payment


def create_payment(
    db: Session,
    order_id: int,
    amount: Decimal,
    status: str,
) -> Payment:
    """Persist a payment record and retrieve its generated values."""

    payment = Payment(
        order_id=order_id,
        amount=amount,
        status=status,
    )

    db.add(payment)
    db.flush()
    db.refresh(payment)

    return payment