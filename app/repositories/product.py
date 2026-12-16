from sqlalchemy import select
from sqlalchemy.orm import Session
from decimal import Decimal
from app.models.product import Product


def get_products(db: Session) -> list[Product]:
    statement = (
        select(Product)
        .where(Product.is_active.is_(True))
        .order_by(Product.id)
    )

    return list(db.scalars(statement).all())


def get_product_by_id(
    db: Session, product_id: int
) -> Product | None:

    statement = select(Product).where(
        Product.id == product_id,
        Product.is_active.is_(True),
    )

    return db.scalars(statement).one_or_none()

def create_product(
    db: Session,
    sku: str,
    name: str,
    price: Decimal,
) -> Product:

    product = Product(
        sku=sku,
        name=name,
        price=price,
    )

    db.add(product)
    db.flush()
    db.refresh(product)

    return product


def get_product_for_update(
    db: Session,
    product_id: int,
) -> Product | None:

    statement = (
        select(Product)
        .where(Product.id == product_id)
        .with_for_update()
    )

    return db.scalars(statement).one_or_none()


def update_product(
    db: Session,
    product: Product,
    name: str | None = None,
    price: Decimal | None = None,
    is_active: bool | None = None,
) -> Product:

    if name is not None:
        product.name = name

    if price is not None:
        product.price = price

    if is_active is not None:
        product.is_active = is_active

    db.flush()
    db.refresh(product)

    return product