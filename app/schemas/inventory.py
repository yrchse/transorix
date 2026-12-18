# Standard library for inventory movement timestamps.
from datetime import datetime

# Pydantic models, validation constraints, and schema configuration.
from pydantic import BaseModel, ConfigDict, Field


class InventoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    available_quantity: int
    reserved_quantity: int

class InventoryRestockRequest(BaseModel):
    """Validate the quantity supplied for an inventory restock."""

    model_config = ConfigDict(extra="forbid")

    # Accept only positive whole numbers within PostgreSQL's integer range.
    quantity: int = Field(
        strict=True,
        gt=0,
        le=2_147_483_647,
    )

class InventoryRestockResponse(InventoryResponse):
    """Return the resulting inventory state and associated audit details."""

    # Identify the movement record created within the transaction.
    movement_id: int

    # Identify the authenticated administrator responsible for the restock.
    actor_user_id: int

    # Describe the quantity change and its database-generated timestamp.
    quantity_delta: int
    created_at: datetime
