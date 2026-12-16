from psycopg.errors import UniqueViolation
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.repositories.product import (
    create_product,
    get_product_for_update,
    update_product,
)

from app.repositories.inventory import create_inventory

from app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    AdminProductResponse,
)

class ProductAlreadyExistsError(Exception):
    pass


class ProductNotFoundError(Exception):
    pass


def create_catalog_product(
    db: Session,
    data: ProductCreate,
) -> AdminProductResponse:

    try:
        product = create_product(
            db,
            sku=data.sku,
            name=data.name,
            price=data.price,
        )

        create_inventory(
            db,
            product_id=product.id,
        )

        response = AdminProductResponse.model_validate(product)

        db.commit()

        return response

    except IntegrityError as exc:

        db.rollback()

        if (
            isinstance(exc.orig, UniqueViolation)
            and exc.orig.diag.constraint_name == "products_sku_key"
        ):
            raise ProductAlreadyExistsError(
                "Product SKU already exists"
            ) from exc

        raise

    except Exception:
        db.rollback()
        raise


def update_catalog_product(
    db: Session,
    product_id: int,
    data: ProductUpdate,
) -> AdminProductResponse:

    try:
        product = get_product_for_update(db, product_id)

        if product is None:
            raise ProductNotFoundError("Product not found")

        product = update_product(
            db,
            product=product,
            name=data.name,
            price=data.price,
            is_active=data.is_active,
        )

        response = AdminProductResponse.model_validate(product)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise