from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.inventory import Inventory


def get_inventory(db: Session) -> list[Inventory]:
    statement = select(Inventory).order_by(Inventory.product_id)

    return list(db.scalars(statement).all())


def get_inventory_by_product_id(
    db: Session, product_id: int
) -> Inventory | None:

    statement = select(Inventory).where(
        Inventory.product_id == product_id
    )

    return db.scalars(statement).one_or_none()

def create_inventory(
    db: Session,
    product_id: int,
) -> Inventory:

    inventory = Inventory(
        product_id=product_id,
    )

    db.add(inventory)
    db.flush()
    db.refresh(inventory)

    return inventory