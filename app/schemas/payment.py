"""Define request and response contracts for simulated payments."""

# Standard types for timestamps, monetary values and payment identifiers.
from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

# Provides schema definitions and request validation.
from pydantic import BaseModel, ConfigDict


class PaymentRequest(BaseModel):
    """Validate the requested outcome of a simulated payment."""

    model_config = ConfigDict(extra="forbid")

    outcome: Literal["succeeded", "failed"]


class PaymentResponse(BaseModel):
    """Represent a payment transaction and its resulting order state."""

    payment_id: int
    payment_reference: UUID
    order_id: int
    amount: Decimal
    payment_status: str
    order_status: str
    created_at: datetime