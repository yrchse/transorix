"""
Provides persistence operations for inventory movement records.

Records inventory changes within the transaction managed
by the inventory service.
"""

# Provides the active database session.
from sqlalchemy.orm import Session

# Supplies the ORM mapping for inventory movement persistence.
from app.models.inventory_movement import InventoryMovement

def create_inventory_movement(
    db: Session,
    product_id: int,
    actor_user_id: int,
    movement_type: str,
    quantity_delta: int,
) -> InventoryMovement:
    """Insert an inventory movement without committing the transaction."""

    movement = InventoryMovement(
        product_id=product_id,
        actor_user_id=actor_user_id,
        movement_type=movement_type,
        quantity_delta=quantity_delta,
    )

    # Persist the pending record and retrieve database-generated attributes.
    db.add(movement)
    db.flush()
    db.refresh(movement)

    return movement