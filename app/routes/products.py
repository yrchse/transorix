from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.product import (
    get_products,
    get_product_by_id,
)
from app.schemas.product import ProductResponse

from fastapi import status

from app.dependencies.auth import require_admin

from app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    AdminProductResponse,
)

from app.services.product import (
    create_catalog_product,
    update_catalog_product,
    ProductAlreadyExistsError,
    ProductNotFoundError,
)

router = APIRouter(
    prefix="/products",
    tags=["Products"],
)


@router.get("", response_model=list[ProductResponse])
def list_products(db: Session = Depends(get_db)):
    return get_products(db)


@router.get("/{product_id}", response_model=ProductResponse)
def retrieve_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    product = get_product_by_id(db, product_id)

    if product is None:
        raise HTTPException(
            status_code=404,
            detail="Product not found",
        )

    return product

@router.post(
    "",
    response_model=AdminProductResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
) -> AdminProductResponse:

    try:
        return create_catalog_product(db, data)

    except ProductAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{product_id}",
    response_model=AdminProductResponse,
    dependencies=[Depends(require_admin)],
)
def update_product(
    product_id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db),
) -> AdminProductResponse:

    try:
        return update_catalog_product(db, product_id, data)

    except ProductNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc