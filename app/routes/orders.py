"""API endpoints for customer order operations."""

# FastAPI routing, dependency injection and HTTP response utilities.
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

# Provides a request-scoped database session.
from app.db.session import get_db

# Identifies the authenticated user.
from app.dependencies.auth import get_current_user
from app.models.user import User

# Defines order request and response contracts.
from app.schemas.order import OrderCreateRequest, OrderResponse

# Provides transactional order orchestration and business exceptions.
from app.services.order import (
    place_order,
    ProductUnavailableError,
    InsufficientInventoryError,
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
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> OrderResponse:
    """Create an order for the authenticated customer."""

    if user.role != "customer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only customers can place orders",
        )

    try:
        return place_order(
            db=db,
            user_id=user.id,
            data=data,
        )

    except ProductUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from None

    except InsufficientInventoryError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from None