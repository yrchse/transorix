# FastAPI utilities for authorization dependencies and HTTP responses.
from fastapi import Depends, HTTPException, status, APIRouter
from sqlalchemy.orm import Session

# Provides the authenticated administrator's ORM type.
from app.models.user import User

# Provides administrator authorization.
from app.dependencies.auth import require_admin

from app.db.session import get_db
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

# Provides transactional restocking and domain-specific exceptions.
from app.services.inventory import (
    restock_inventory,
    InventoryNotFoundError,
    InventoryStockLimitError,
)

router = APIRouter(
    prefix="/inventory",
    tags=["Inventory"],
    dependencies=[Depends(require_admin)],
)

@router.get("", response_model=list[InventoryResponse])
def list_inventory(db: Session = Depends(get_db)):
    return get_inventory(db)


@router.get("/{product_id}", response_model=InventoryResponse)
def retrieve_inventory(
    product_id: int,
    db: Session = Depends(get_db),
):
    inventory = get_inventory_by_product_id(db, product_id)

    if inventory is None:
        raise HTTPException(
            status_code=404,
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
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
) -> InventoryRestockResponse:
    """Allow an authenticated administrator to replenish product inventory."""

    try:
        # Delegate stock replenishment and audit persistence to the service.
        return restock_inventory(
            db=db,
            product_id=product_id,
            actor_user_id=admin.id,
            data=data,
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