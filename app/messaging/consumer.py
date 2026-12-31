"""Consume and validate Transorix Kafka business events."""

# Define the callable contract for business event handlers.
from collections.abc import Callable

# Provide Kafka consumption, message metadata and error handling.
from confluent_kafka import Consumer, KafkaException, Message

# Validate incoming events against business event contracts.
from pydantic import TypeAdapter, ValidationError

# Load centralized Kafka connection settings.
from app.core.config import KafkaSettings

# Reference validated business event contracts.
from app.schemas.event import BusinessEvent


# Reuse the event schema validator across consumed messages.
EVENT_ADAPTER = TypeAdapter(BusinessEvent)


class EventConsumptionError(Exception):
    """Indicate a consumer, validation or offset commit failure."""


class KafkaEventConsumer:
    """Consume business events with explicit offset management."""

    def __init__(
        self,
        settings: KafkaSettings,
        group_id: str,
    ) -> None:
        """Initialize a reusable Kafka consumer with manual offset control."""

        if not group_id.strip():
            raise ValueError("A consumer group ID is required.")

        self._consumer = Consumer({
            "bootstrap.servers": settings.kafka_bootstrap_servers,
            "broker.address.family": settings.kafka_broker_address_family,
            "client.id": "transorix-event-consumer",

            # Identify the consumer group.
            "group.id": group_id,

            # Start from the earliest record when no valid offset exists.
            "auto.offset.reset": "earliest",

            # Commit offsets explicitly after successful processing.
            "enable.auto.commit": False,

            # Prevent automatic offset storage upon message delivery.
            "enable.auto.offset.store": False,

            # Prevent accidental creation of incorrectly named topics.
            "allow.auto.create.topics": False,
        })

    @staticmethod
    def _deserialize(message: Message) -> BusinessEvent:
        """Deserialize and validate an incoming Kafka message."""

        # Retrieve the serialized event payload.
        value = message.value()

        # Identify the record for error reporting.
        location = (
            f"{message.topic()}"
            f"[{message.partition()}]"
            f"@{message.offset()}"
        )

        # Reject messages without an event payload.
        if value is None:
            raise EventConsumptionError(
                f"Null event at {location}"
            )

        try:
            # Parse JSON bytes and validate the business event contract.
            return EVENT_ADAPTER.validate_json(value)

        except ValidationError as exc:
            raise EventConsumptionError(
                f"Invalid event at {location}"
            ) from exc

    def _commit(self, message: Message) -> None:
        """Commit the next offset after successful event processing."""

        # Wait for broker confirmation of the offset commit.
        results = self._consumer.commit(
            message=message,
            asynchronous=False,
        )

        # Reject unconfirmed offset commits.
        if not results:
            raise EventConsumptionError(
                "Offset commit was not confirmed."
            )

        # Check individual partition commit results.
        for result in results:
            if result.error is not None:
                raise EventConsumptionError(
                    f"Commit failed: {result.error}"
                )

    def run(
        self,
        topics: list[str],
        handler: Callable[[BusinessEvent], None] | None = None,
    ) -> None:
        """Continuously consume events until shutdown or failure."""

        try:
            # Require at least one subscription topic.
            if not topics:
                raise ValueError(
                    "At least one topic is required."
                )

            # Subscribe once before entering the polling loop.
            self._consumer.subscribe(topics)

            while True:
                # Wait up to one second for a Kafka message.
                message = self._consumer.poll(1.0)

                # Continue polling when no message is available.
                if message is None:
                    continue

                # Reject Kafka-reported consumption errors.
                error = message.error()

                if error is not None:
                    raise EventConsumptionError(
                        f"Kafka poll failed: {error}"
                    )

                # Deserialize and validate the received event.
               # Deserialize and validate the received event.
                try:
                    event = self._deserialize(message)

                except EventConsumptionError as exc:
                    # Skip malformed historical records during preview only.
                    if handler is None:
                        print(f"Skipping invalid event: {exc}", flush=True)
                        continue

                # Prevent production consumers from silently losing events.
                        raise

                # Preview events without committing offsets.
                if handler is None:
                    print(
                        f"topic={message.topic()} "
                        f"partition={message.partition()} "
                        f"offset={message.offset()} "
                        f"event_id={event.event_id}",
                        flush=True,
                    )

                    continue

                # Execute the business event handler.
                # The handler must complete its database transaction
                # successfully before returning.
                handler(event)

                # Commit only after successful durable processing.
                self._commit(message)

        except KafkaException as exc:
            raise EventConsumptionError(
                f"Kafka operation failed: {exc}"
            ) from exc

        finally:
            # Release consumer resources and leave the consumer group.
            self._consumer.close()


def main() -> None:
    """Run the Kafka consumer against the smoke-test topic."""

    # Initialize centralized Kafka settings.
    settings = KafkaSettings()

    # Create an isolated consumer group for local verification.
    consumer = KafkaEventConsumer(
        settings=settings,
        group_id="transorix-smoke-preview-v1",
    )

    try:
        # Consume events from the existing smoke-test topic.
        consumer.run(
            topics=["transorix.smoke-test"],
        )

    except KeyboardInterrupt:
        print("Consumer stopped.")


if __name__ == "__main__":
    main()