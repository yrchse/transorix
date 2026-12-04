from sqlalchemy import select
from sqlalchemy.orm import Session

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