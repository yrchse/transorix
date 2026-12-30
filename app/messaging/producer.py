"""Publish validated business events and verify Kafka delivery."""

# Represent successful delivery metadata as an immutable value object.
from dataclasses import dataclass

# Provide Kafka publication, delivery metadata and error handling.
from confluent_kafka import (
    KafkaError,
    KafkaException,
    Message,
    Producer,
)

# Load centralized Kafka connection settings.
from app.core.config import KafkaSettings

# Resolve the destination topic and aggregate-based partition key.
from app.messaging.routing import (
    resolve_partition_key,
    resolve_topic,
)

# Reference validated business event contracts.
from app.schemas.event import BusinessEvent


@dataclass(frozen=True)
class DeliveryReceipt:
    """Represent the broker-confirmed location of a published event."""

    topic: str
    partition: int
    offset: int


class EventPublicationError(Exception):
    """Indicate that Kafka event delivery could not be confirmed."""


class KafkaEventProducer:
    """Publish business events with broker delivery confirmation."""

    def __init__(self, settings: KafkaSettings) -> None:
        """Initialize a reusable Kafka producer with reliable delivery settings."""

        self._producer = Producer({
            "bootstrap.servers": settings.kafka_bootstrap_servers,
            "broker.address.family": settings.kafka_broker_address_family,
            "client.id": "transorix-event-producer",

            # Require acknowledgement from all in-sync replicas.
            "acks": "all",

            # Prevent duplicate writes during eligible producer retries.
            "enable.idempotence": True,

            # Bound the time spent attempting message delivery.
            "delivery.timeout.ms": 15000,

            # Prevent accidental creation of incorrectly named topics.
            "allow.auto.create.topics": False,
        })

    def publish(self, event: BusinessEvent) -> DeliveryReceipt:
        """Publish an event and return its confirmed Kafka location."""

        # Determine the destination using centralized routing rules.
        topic = resolve_topic(event)
        partition_key = resolve_partition_key(event)

        # Serialize the complete event and encode it for transmission.
        message_value = event.model_dump_json().encode("utf-8")
        message_key = partition_key.encode("utf-8")

        # Capture publication results for the current event.
        receipt: DeliveryReceipt | None = None
        delivery_error: KafkaError | None = None

        # Record the final delivery result reported by the Kafka client.
        def on_delivery(
            error: KafkaError | None,
            message: Message,
        ) -> None:
            nonlocal receipt, delivery_error

            if error is not None:
                delivery_error = error
                return

            receipt = DeliveryReceipt(
                topic=message.topic(),
                partition=message.partition(),
                offset=message.offset(),
            )

        try:
            # Queue the event for publication with its delivery callback.
            self._producer.produce(
                topic=topic,
                key=message_key,
                value=message_value,
                on_delivery=on_delivery,
            )

            # Wait for queued delivery reports within a bounded time.
            self._producer.flush(timeout=20)

        except (BufferError, KafkaException) as exc:
            raise EventPublicationError(
                f"Unable to publish event {event.event_id}"
            ) from exc

        # Reject broker-reported publication failures.
        if delivery_error is not None:
            raise EventPublicationError(
                f"Delivery failed for event {event.event_id}: "
                f"{delivery_error}"
            )

        # Never report success without a confirmed delivery receipt.
        if receipt is None:
            raise EventPublicationError(
                f"Delivery unconfirmed for event {event.event_id}"
            )

        return receipt