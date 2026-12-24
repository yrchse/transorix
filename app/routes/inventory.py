"""Expose administrator-controlled inventory and idempotent restocking APIs."""

# Provides HTTP routing, dependency injection, header validation and errors.
from fastapi import APIRouter, Depends, Header, HTTPException, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

# Provides database sessions and authenticated administrator authorization.
from app.db.session import get_db
from app.models.user import User
from app.dependencies.auth import require_admin

# Provides inventory retrieval operations.
from app.repositories.inventory import (
    get_inventory,
    get_inventory_by_product_id,
)

# Defines inventory retrieval and restocking API contracts.
from app.schemas.inventory import (
    InventoryResponse,
    InventoryRestockRequest,
    InventoryRestockResponse,
)

# Provides restocking business logic and domain-specific exceptions.
from app.services.inventory import (
    restock_inventory,
    InventoryNotFoundError,
    InventoryStockLimitError,
)

# Provides duplicate request handling and atomic transaction coordination.
from app.services.idempotency import (
    execute_idempotent_operation,
    IdempotencyConflictError,
    IdempotencyInProgressError,
)


router = APIRouter(
    prefix="/inventory",
    tags=["Inventory"],
    dependencies=[Depends(require_admin)],
)


@router.get("", response_model=list[InventoryResponse])
def list_inventory(
    db: Session = Depends(get_db),
):
    """Retrieve all inventory records for an authorized administrator."""

    return get_inventory(db)


@router.get(
    "/{product_id}",
    response_model=InventoryResponse,
)
def retrieve_inventory(
    product_id: int,
    db: Session = Depends(get_db),
):
    """Retrieve inventory associated with a specific product."""

    inventory = get_inventory_by_product_id(db, product_id)

    if inventory is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory record not found",
        )

    return inventory


@router.post(
    "/{product_id}/restock",
    response_model=InventoryRestockResponse,
    status_code=status.HTTP_200_OK,
)
def restock_product_endpoint(
    product_id: int,
    data: InventoryRestockRequest,
    idempotency_key: str = Header(
        ...,
        alias="Idempotency-Key",
        min_length=1,
        max_length=128,
        pattern=r"^[!-~]+$",
    ),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> JSONResponse:
    """Replenish inventory while preventing duplicate restocking."""

    # Include the product identifier in the request fingerprint.
    request_data = {
        "product_id": product_id,
        "data": data.model_dump(mode="json"),
    }

    try:
        # Delegate request execution and transaction ownership.
        response_code, response_body = execute_idempotent_operation(
            db=db,
            user_id=admin.id,
            operation="restock_inventory",
            key=idempotency_key,
            request_data=request_data,
            business_operation=lambda: restock_inventory(
                db=db,
                product_id=product_id,
                actor_user_id=admin.id,
                data=data,
            ),
            response_status_code=status.HTTP_200_OK,
        )

        # Return the original or previously persisted response.
        return JSONResponse(
            status_code=response_code,
            content=response_body,
        )

    except InventoryNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory record not found",
        ) from None

    except InventoryStockLimitError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Inventory stock limit exceeded",
        ) from None

    except (
        IdempotencyConflictError,
        IdempotencyInProgressError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from None