"""Verify live Kafka event publication using a synthetic order event."""

from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

from app.core.config import KafkaSettings
from app.messaging.producer import KafkaEventProducer
from app.messaging.routing import resolve_topic
from app.messaging.topics import KafkaTopic
from app.schemas.event import OrderCreatedEvent, OrderCreatedPayload


# Isolate smoke-test events from business topics.
SMOKE_TEST_TOPIC = "transorix.smoke-test"


def main() -> None:
    """Publish a validated order event and display its delivery receipt."""

    # Initialize Kafka connection settings and producer.
    settings = KafkaSettings()
    producer = KafkaEventProducer(settings)

    # Construct a validated order creation event.
    event = OrderCreatedEvent(
        event_id=uuid4(),
        event_type="order.created",
        schema_version=1,
        aggregate_id=101,
        occurred_at=datetime.now(UTC),
        payload=OrderCreatedPayload(
            user_id=12,
            total_amount=Decimal("2500.00"),
        ),
    )

    # Verify the original business routing configuration.
    if resolve_topic(event) != KafkaTopic.ORDERS.value:
        raise RuntimeError("Incorrect order event routing.")

    print("Publishing order event...")
    print(f"Event ID: {event.event_id}")
    print(f"Event type: {event.event_type}")
    print(f"Aggregate ID: {event.aggregate_id}")

    # Temporarily redirect publication to the isolated smoke-test topic.
    with patch(
        "app.messaging.producer.resolve_topic",
        return_value=SMOKE_TEST_TOPIC,
    ):
        receipt = producer.publish(event)

    # Display broker-confirmed delivery metadata.
    print("\nEvent published successfully.")
    print(f"Topic: {receipt.topic}")
    print(f"Partition: {receipt.partition}")
    print(f"Offset: {receipt.offset}")


if __name__ == "__main__":
    main()