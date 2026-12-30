"""Provision the Kafka topics required by Transorix V2."""

# Handle Kafka administration errors and broker exceptions.
from confluent_kafka import KafkaError, KafkaException

# Provide administrative operations and topic creation definitions.
from confluent_kafka.admin import AdminClient, NewTopic

# Load validated Kafka connection settings.
from app.core.config import KafkaSettings

# Import centralized business topic definitions.
from app.messaging.topics import KafkaTopic


def provision_topics() -> None:
    """Create required Kafka topics while preserving existing topics."""

    # Retrieve the configured Kafka broker connection parameters.
    settings = KafkaSettings()

    # Establish administrative communication with the Kafka cluster.
    admin = AdminClient({
        "bootstrap.servers": settings.kafka_bootstrap_servers,
        "broker.address.family": settings.kafka_broker_address_family,
    })

    # Configure partitions and replication for local development.
    topics = [
        NewTopic(
            topic.value,
            num_partitions=3,
            replication_factor=1,
        )
        for topic in KafkaTopic
    ]

    # Submit asynchronous topic creation requests.
    futures = admin.create_topics(
        topics,
        request_timeout=15,
    )

    # Verify each creation request and propagate unexpected failures.
    for topic, future in futures.items():
        try:
            future.result()
            print(f"Created topic: {topic}")

        except KafkaException as exc:
            if exc.args[0].code() == KafkaError.TOPIC_ALREADY_EXISTS:
                print(f"Topic already exists: {topic}")
            else:
                raise


# Execute provisioning only when invoked directly.
if __name__ == "__main__":
    provision_topics()