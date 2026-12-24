"""Expose idempotent simulated payment operations."""

# Provides HTTP routing, header validation and response handling.
from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

# Provides database sessions and authenticated customer identity.
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User

# Defines payment request and response contracts.
from app.schemas.payment import PaymentRequest, PaymentResponse

# Provides payment lifecycle processing.
from app.services.payment import (
    process_payment,
    OrderNotFoundError,
    InvalidOrderStateError,
    InventoryReservationError,
)

# Provides duplicate request handling and transaction coordination.
from app.services.idempotency import (
    execute_idempotent_operation,
    IdempotencyConflictError,
    IdempotencyInProgressError,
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
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=128,
        pattern=r"^[!-~]+$",
    ),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> JSONResponse:
    """Process or replay a simulated payment for an owned order."""

    if user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Customer access required",
        )

    # Include the resource identifier in the request fingerprint.
    request_data = {
        "order_id": order_id,
        "data": data.model_dump(mode="json"),
    }

    try:
        response_code, response_body = execute_idempotent_operation(
            db=db,
            user_id=user.id,
            operation="process_payment",
            key=idempotency_key,
            request_data=request_data,
            business_operation=lambda: process_payment(
                db=db,
                order_id=order_id,
                user_id=user.id,
                data=data,
            ),
            response_status_code=status.HTTP_201_CREATED,
        )

        return JSONResponse(
            status_code=response_code,
            content=response_body,
        )

    except OrderNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None

    except (
        InvalidOrderStateError,
        InventoryReservationError,
        IdempotencyConflictError,
        IdempotencyInProgressError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from None