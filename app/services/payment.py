"""Coordinate simulated payments and inventory reservation lifecycles."""

# Provides the shared transactional database session.
from sqlalchemy.orm import Session

# Provides order retrieval, row locking and lifecycle updates.
from app.repositories.order import (
    get_order_for_payment,
    get_order_items,
    update_order_status,
)

# Provides atomic reservation consumption and restoration.
from app.repositories.inventory import (
    consume_reserved_inventory,
    release_reserved_inventory,
)

# Persists the final payment transaction.
from app.repositories.payment import create_payment

# Defines validated payment requests and response contracts.
from app.schemas.payment import PaymentRequest, PaymentResponse

class OrderNotFoundError(Exception):
    """Indicate that an accessible order does not exist."""


class InvalidOrderStateError(Exception):
    """Indicate that an order cannot accept another payment."""


class InventoryReservationError(Exception):
    """Indicate that inventory reservations cannot be finalized."""

def process_payment(
    db: Session,
    order_id: int,
    user_id: int,
    data: PaymentRequest,
    ) -> PaymentResponse:
    
    """Process a simulated payment and finalize its order transaction."""

    try:
        # Lock the order and verify customer ownership.
        order = get_order_for_payment(db, order_id, user_id)

        if order is None:
            raise OrderNotFoundError("Order not found")

        # Allow payment only for orders awaiting payment.
        if order.status != "pending_payment":
            raise InvalidOrderStateError(
                "Order is not awaiting payment"
            )

        # Retrieve purchase lines in deterministic product order.
        order_items = get_order_items(db, order.id)

        if not order_items:
            raise InvalidOrderStateError("Order has no purchase items")

        # Determine the inventory operation and resulting order state.
        if data.outcome == "succeeded":
            inventory_operation = consume_reserved_inventory
            order_status = "confirmed"
        else:
            inventory_operation = release_reserved_inventory
            order_status = "cancelled"

        # Finalize reservations for every purchase line.
        for item in order_items:
            updated = inventory_operation(
                db,
                item.product_id,
                item.quantity,
            )

            if not updated:
                raise InventoryReservationError(
                    "Unable to finalize inventory reservation"
                )

        # Persist the payment using the original order amount.
        payment = create_payment(
            db=db,
            order_id=order.id,
            amount=order.total_amount,
            status=data.outcome,
        )

        # Persist the resulting order lifecycle state.
        update_order_status(db, order, order_status)

        # Construct the response before committing the transaction.
        response = PaymentResponse(
            payment_id=payment.id,
            payment_reference=payment.payment_reference,
            order_id=order.id,
            amount=payment.amount,
            payment_status=payment.status,
            order_status=order.status,
            created_at=payment.created_at,
        )

        # Commit payment, order state and inventory changes together.
        db.commit()

        return response

    except Exception:
        # Roll back every operation if any part of the transaction fails.
        db.rollback()
        raise