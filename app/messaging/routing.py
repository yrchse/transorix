"""Resolve Kafka destinations and partition keys for business events."""

# Retrieve centralized Kafka topic definitions.
from app.messaging.topics import KafkaTopic

# Reference the supported business event contracts.
from app.schemas.event import BusinessEvent


# Map business event types to their corresponding Kafka topics.
EVENT_TOPIC_MAP: dict[str, KafkaTopic] = {
    "order.created": KafkaTopic.ORDERS,
    "payment.succeeded": KafkaTopic.ORDERS,
    "payment.failed": KafkaTopic.ORDERS,
    "inventory.restocked": KafkaTopic.INVENTORY,
    "inventory.reserved": KafkaTopic.INVENTORY,
    "inventory.released": KafkaTopic.INVENTORY,
}


def resolve_topic(event: BusinessEvent) -> str:
    """Determine the destination topic for a validated business event."""

    topic = EVENT_TOPIC_MAP.get(event.event_type)

    # Prevent publication when an event has no configured destination.
    if topic is None:
        raise ValueError(
            f"No Kafka topic configured for event: {event.event_type}"
        )

    return topic.value


def resolve_partition_key(event: BusinessEvent) -> str:
    """Route events belonging to the same aggregate using a consistent key."""

    return str(event.aggregate_id)