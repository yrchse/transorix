"""Centralized Kafka topic definitions for Transorix messaging."""

# Provide string-based enumerations for consistent topic references.
from enum import StrEnum


class KafkaTopic(StrEnum):
    """Define the versioned business topics used by Kafka clients."""

    # Order creation, payment outcomes and order lifecycle events.
    ORDERS = "transorix.orders.v1"

    # Inventory reservations, releases and stock replenishment events.
    INVENTORY = "transorix.inventory.v1"

    # Commands requesting order lifecycle operations.
    ORDER_COMMANDS = "transorix.order-commands.v1"