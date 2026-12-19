"""Expose API endpoints for simulated payment processing."""

# FastAPI utilities for routing, dependencies and HTTP errors.
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

# Provides the database session and authenticated user identity.
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User

# Defines payment request and response contracts.
from app.schemas.payment import PaymentRequest, PaymentResponse

# Provides payment orchestration and business exceptions.
from app.services.payment import (
    process_payment,
    OrderNotFoundError,
    InvalidOrderStateError,
    InventoryReservationError,
)


router = APIRouter(
    prefix="/orders",
    tags=["Payments"],
)


@router.post(
    "/{order_id}/payment",
    response_model=PaymentResponse,
    status_code=status.HTTP_201_CREATED,
)
def process_payment_endpoint(
    order_id: int,
    data: PaymentRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> PaymentResponse:
    """Process a simulated payment for an authenticated customer's order."""

    if user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customers can process payments",
        )

    try:
        return process_payment(
            db=db,
            order_id=order_id,
            user_id=user.id,
            data=data,
        )

    except OrderNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None

    except (InvalidOrderStateError, InventoryReservationError) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from None