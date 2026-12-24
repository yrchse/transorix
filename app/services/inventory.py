"""Coordinate inventory replenishment and movement auditing."""

# Provides the shared transactional database session.
from sqlalchemy.orm import Session

# Provides inventory retrieval and atomic stock increments.
from app.repositories.inventory import (
    get_inventory_by_product_id,
    increment_inventory,
)

# Provides inventory movement persistence.
from app.repositories.inventory_movement import (
    create_inventory_movement,
)

# Defines restocking request and response contracts.
from app.schemas.inventory import (
    InventoryRestockRequest,
    InventoryRestockResponse,
)


class InventoryNotFoundError(Exception):
    """Indicate that the requested inventory does not exist."""


class InventoryStockLimitError(Exception):
    """Indicate that replenishment exceeds the supported stock limit."""


def restock_inventory(
    db: Session,
    product_id: int,
    actor_user_id: int,
    data: InventoryRestockRequest,
) -> InventoryRestockResponse:
    """Replenish stock within a caller-managed transaction."""

    # Perform the stock increment directly in PostgreSQL.
    inventory = increment_inventory(
        db=db,
        product_id=product_id,
        quantity=data.quantity,
    )

    # Distinguish missing inventory from rejected stock increments.
    if inventory is None:
        existing_inventory = get_inventory_by_product_id(
            db=db,
            product_id=product_id,
        )

        if existing_inventory is None:
            raise InventoryNotFoundError()

        raise InventoryStockLimitError()

    # Record the administrator and corresponding quantity change.
    movement = create_inventory_movement(
        db=db,
        product_id=product_id,
        actor_user_id=actor_user_id,
        movement_type="restock",
        quantity_delta=data.quantity,
    )

    # Return the inventory state and audit information.
    return InventoryRestockResponse(
        product_id=inventory.product_id,
        available_quantity=inventory.available_quantity,
        reserved_quantity=inventory.reserved_quantity,
        movement_id=movement.id,
        actor_user_id=movement.actor_user_id,
        quantity_delta=movement.quantity_delta,
        created_at=movement.created_at,
    )