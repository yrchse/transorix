"""Define request validation and response contracts for customer orders."""

# Standard types for timestamps and precise monetary values.
from datetime import datetime
from decimal import Decimal

# Pydantic models, field constraints and model-level validation.
from pydantic import BaseModel, ConfigDict, Field, model_validator

class OrderItemRequest(BaseModel):
    """Validate an individual product requested by a customer."""

    model_config = ConfigDict(extra="forbid")

    product_id: int = Field(strict=True, gt=0, le=2_147_483_647)
    quantity: int = Field(strict=True, gt=0, le=1000)

class OrderCreateRequest(BaseModel):
    """Validate the collection of products in a customer order."""

    model_config = ConfigDict(extra="forbid")

    items: list[OrderItemRequest] = Field(
        min_length=1,
        max_length=100,
    )

    @model_validator(mode="after")
    def validate_unique_products(self):
        """Prevent duplicate product entries within an order."""

        product_ids = [item.product_id for item in self.items]

        if len(product_ids) != len(set(product_ids)):
            raise ValueError("Duplicate products are not permitted")

        return self

class OrderItemResponse(BaseModel):
    """Represent an individual purchase line."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    quantity: int
    unit_price: Decimal

class OrderResponse(BaseModel):
    """Represent a customer order and its associated purchase lines."""

    id: int
    user_id: int
    status: str
    total_amount: Decimal
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]

