from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.dependencies.auth import require_admin
from app.db.session import get_db
from app.repositories.inventory import (
    get_inventory,
    get_inventory_by_product_id,
)
from app.schemas.inventory import InventoryResponse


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