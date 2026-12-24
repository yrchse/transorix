"""Expose authenticated and idempotent customer order operations."""

# Provides HTTP routing, dependency injection and response handling.
from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

# Provides database sessions and authenticated customer identity.
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User

# Defines order request and response contracts.
from app.schemas.order import OrderCreateRequest, OrderResponse

# Provides transactional order creation.
from app.services.order import (
    place_order,
    ProductUnavailableError,
    InsufficientInventoryError,
)

# Provides duplicate request handling and transaction coordination.
from app.services.idempotency import (
    execute_idempotent_operation,
    IdempotencyConflictError,
    IdempotencyInProgressError,
)


router = APIRouter(
    prefix="/orders",
    tags=["Orders"],
)


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_order_endpoint(
    data: OrderCreateRequest,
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
    """Create or replay an authenticated customer order."""

    if user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Customer access required",
        )

    # Normalize product ordering for equivalent request fingerprints.
    request_data = data.model_dump(mode="json")

    request_data["items"] = sorted(
        request_data["items"],
        key=lambda item: item["product_id"],
    )

    try:
        response_code, response_body = execute_idempotent_operation(
            db=db,
            user_id=user.id,
            operation="create_order",
            key=idempotency_key,
            request_data=request_data,
            business_operation=lambda: place_order(
                db=db,
                user_id=user.id,
                data=data,
            ),
            response_status_code=status.HTTP_201_CREATED,
        )

        return JSONResponse(
            status_code=response_code,
            content=response_body,
        )

    except ProductUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None

    except (
        InsufficientInventoryError,
        IdempotencyConflictError,
        IdempotencyInProgressError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from None