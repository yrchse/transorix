"""Define versioned event contracts for distributed business operations."""

# Preserve monetary precision and define event type annotations.
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

# Validate event metadata, payloads and supported event structures.
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
)


class EventModel(BaseModel):
    """Apply common validation rules to event contracts."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )


class EventEnvelope(EventModel):
    """Define the common metadata shared by all business events."""

    event_id: UUID

    schema_version: Literal[1]

    aggregate_id: int = Field(
        strict=True,
        gt=0,
    )

    occurred_at: AwareDatetime


class OrderCreatedPayload(EventModel):
    """Describe the customer and value of a newly created order."""

    user_id: int = Field(
        strict=True,
        gt=0,
    )

    total_amount: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=2,
    )


class PaymentPayload(EventModel):
    """Describe the payment associated with an order."""

    payment_id: int = Field(
        strict=True,
        gt=0,
    )

    payment_reference: UUID

    amount: Decimal = Field(
        gt=0,
        max_digits=18,
        decimal_places=2,
    )


class InventoryRestockedPayload(EventModel):
    """Describe a stock replenishment performed by an administrator."""

    movement_id: int = Field(
        strict=True,
        gt=0,
    )

    actor_user_id: int = Field(
        strict=True,
        gt=0,
    )

    quantity_delta: int = Field(
        strict=True,
        gt=0,
        le=2_147_483_647,
    )


class InventoryReservationPayload(EventModel):
    """Describe inventory reserved or released for an order."""

    order_id: int = Field(
        strict=True,
        gt=0,
    )

    quantity: int = Field(
        strict=True,
        gt=0,
        le=2_147_483_647,
    )


class OrderCreatedEvent(EventEnvelope):
    """Represent a successfully created order."""

    event_type: Literal["order.created"]

    payload: OrderCreatedPayload


class PaymentSucceededEvent(EventEnvelope):
    """Represent a successful payment outcome."""

    event_type: Literal["payment.succeeded"]

    payload: PaymentPayload


class PaymentFailedEvent(EventEnvelope):
    """Represent an unsuccessful payment outcome."""

    event_type: Literal["payment.failed"]

    payload: PaymentPayload


class InventoryRestockedEvent(EventEnvelope):
    """Represent a completed inventory replenishment."""

    event_type: Literal["inventory.restocked"]

    payload: InventoryRestockedPayload


class InventoryReservedEvent(EventEnvelope):
    """Represent inventory reserved for a pending order."""

    event_type: Literal["inventory.reserved"]

    payload: InventoryReservationPayload


class InventoryReleasedEvent(EventEnvelope):
    """Represent inventory released after a reservation ends."""

    event_type: Literal["inventory.released"]

    payload: InventoryReservationPayload


# Select the appropriate event schema using the event type.
BusinessEvent = Annotated[
    OrderCreatedEvent
    | PaymentSucceededEvent
    | PaymentFailedEvent
    | InventoryRestockedEvent
    | InventoryReservedEvent
    | InventoryReleasedEvent,
    Field(discriminator="event_type"),
]


# Provide a reusable validator for incoming business events.
business_event_adapter = TypeAdapter(BusinessEvent)