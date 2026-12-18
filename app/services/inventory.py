"""
Coordinates inventory business operations and transaction boundaries.

Ensures that stock replenishment and its corresponding movement
record are persisted atomically.
"""

# Provides the database session for transaction management.
from sqlalchemy.orm import Session

# Supplies the inventory retrieval and atomic increment operations.
from app.repositories.inventory import (
    get_inventory_by_product_id,
    increment_inventory,
)

# Supplies movement history persistence.
from app.repositories.inventory_movement import create_inventory_movement

# Defines the validated restocking request and response structures.
from app.schemas.inventory import (
    InventoryRestockRequest,
    InventoryRestockResponse,
)

class InventoryNotFoundError(Exception):
    """Indicates that the requested inventory record does not exist."""
    pass

class InventoryStockLimitError(Exception):
    """Indicates that replenishment exceeds the supported stock limit."""
    pass

def restock_inventory(
    db: Session,
    product_id: int,
    actor_user_id: int,
    data: InventoryRestockRequest,
) -> InventoryRestockResponse:
    """Increase available stock and record the movement atomically."""

    try:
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

        # Record the authenticated administrator and quantity change.
        movement = create_inventory_movement(
            db=db,
            product_id=product_id,
            actor_user_id=actor_user_id,
            movement_type="restock",
            quantity_delta=data.quantity,
        )

        # Capture the response before committing the transaction.
        response = InventoryRestockResponse(
            product_id=inventory.product_id,
            available_quantity=inventory.available_quantity,
            reserved_quantity=inventory.reserved_quantity,
            movement_id=movement.id,
            actor_user_id=movement.actor_user_id,
            quantity_delta=movement.quantity_delta,
            created_at=movement.created_at,
        )

        # Finalize both database operations together.
        db.commit()

        return response

    except Exception:
        # Undo uncommitted changes and propagate the original failure.
        db.rollback()
        raise