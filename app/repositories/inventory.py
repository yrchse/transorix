# SQLAlchemy operations for inventory retrieval and stock updates.
from sqlalchemy import select, update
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

def increment_inventory(
    db: Session,
    product_id: int,
    quantity: int,
) -> Inventory | None:
    """Atomically increase available stock without exceeding integer limits."""

    # Increment the current database value rather than overwriting
    # it with a previously retrieved quantity.
    statement = (
        update(Inventory)
        .where(
            Inventory.product_id == product_id,
            Inventory.available_quantity <= 2_147_483_647 - quantity - Inventory.reserved_quantity,
        )
        .values(
            available_quantity=Inventory.available_quantity + quantity
        )
        .returning(Inventory)
        .execution_options(populate_existing=True)
    )

    return db.scalars(statement).one_or_none()

def reserve_inventory(
    db: Session,
    product_id: int,
    quantity: int,
) -> bool:
    """Atomically transfer available stock into reserved inventory."""

    statement = (
        update(Inventory)
        .where(
            Inventory.product_id == product_id,
            Inventory.available_quantity >= quantity,
            Inventory.reserved_quantity <= 2_147_483_647 - quantity,
        )
        .values(
            available_quantity=Inventory.available_quantity - quantity,
            reserved_quantity=Inventory.reserved_quantity + quantity,
        )
        .returning(Inventory.product_id)
    )

    return db.execute(statement).scalar_one_or_none() is not None


def consume_reserved_inventory(
    db: Session,
    product_id: int,
    quantity: int,
) -> bool:
    """Consume reserved stock after successful payment."""

    statement = (
        update(Inventory)
        .where(
            Inventory.product_id == product_id,
            Inventory.reserved_quantity >= quantity,
        )
        .values(
            reserved_quantity=Inventory.reserved_quantity - quantity,
        )
        .returning(Inventory.product_id)
    )

    return db.execute(statement).scalar_one_or_none() is not None


def release_reserved_inventory(
    db: Session,
    product_id: int,
    quantity: int,
) -> bool:
    """Restore reserved stock after an unsuccessful payment."""

    statement = (
        update(Inventory)
        .where(
            Inventory.product_id == product_id,
            Inventory.reserved_quantity >= quantity,
            Inventory.available_quantity <= 2_147_483_647 - quantity,
        )
        .values(
            available_quantity=Inventory.available_quantity + quantity,
            reserved_quantity=Inventory.reserved_quantity - quantity,
        )
        .returning(Inventory.product_id)
    )

    return db.execute(statement).scalar_one_or_none() is not None