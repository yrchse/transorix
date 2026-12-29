"""Provision the Kafka topics required by Transorix V2."""

# Read infrastructure configuration from environment variables.
import os

# Handle Kafka administration errors.
from confluent_kafka import KafkaError, KafkaException

# Create and manage Kafka topics programmatically.
from confluent_kafka.admin import AdminClient, NewTopic

# Define the versioned business messaging channels.
TOPICS = (
    "transorix.orders.v1",
    "transorix.inventory.v1",
    "transorix.order-commands.v1",
)


def provision_topics() -> None:
    """Create the required topics without duplicating existing topics."""

    # Establish a connection to the Kafka broker.
    admin = AdminClient({
        "bootstrap.servers": os.getenv(
            "KAFKA_BOOTSTRAP_SERVERS",
            "localhost:9092",
        ),
        "broker.address.family": "v4",
    })

    # Configure partitions and replication for local development.
    topics = [
        NewTopic(
            topic,
            num_partitions=3,
            replication_factor=1,
        )
        for topic in TOPICS
    ]

    # Submit topic creation requests to Kafka.
    futures = admin.create_topics(
        topics,
        request_timeout=15,
    )

    # Verify the result of every topic creation request.
    for topic, future in futures.items():
        try:
            future.result()
            print(f"Created topic: {topic}")

        except KafkaException as exc:
            if exc.args[0].code() == KafkaError.TOPIC_ALREADY_EXISTS:
                print(f"Topic already exists: {topic}")
            else:
                raise


# Execute provisioning only when the script is run directly.
if __name__ == "__main__":
    provision_topics()