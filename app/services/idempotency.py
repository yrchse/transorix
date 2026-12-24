"""Coordinate idempotent request execution and atomic response persistence."""

# Generate deterministic SHA-256 fingerprints from request data.
import hashlib
import json

# Support reusable business operations and structured response values.
from collections.abc import Callable
from typing import Any

# Provide response serialization and transactional database sessions.
from pydantic import BaseModel
from sqlalchemy.orm import Session

# Provide request claiming, retrieval and response persistence operations.
from app.repositories.idempotency import (
    claim_idempotency_key,
    get_idempotency_key,
    complete_idempotency_key,
)


class IdempotencyConflictError(Exception):
    """Indicate that a key was reused with different request data."""


class IdempotencyInProgressError(Exception):
    """Indicate that an existing request has not been completed."""


def generate_request_hash(
    request_data: dict[str, Any],
) -> str:
    """Generate a deterministic SHA-256 fingerprint of request data."""

    serialized_data = json.dumps(
        request_data,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )

    return hashlib.sha256(
        serialized_data.encode("utf-8")
    ).hexdigest()


def execute_idempotent_operation(
    db: Session,
    user_id: int,
    operation: str,
    key: str,
    request_data: dict[str, Any],
    business_operation: Callable[[], BaseModel],
    response_status_code: int,
) -> tuple[int, dict[str, Any]]:
    """Execute or replay a business operation within one transaction."""

    try:
        # Generate a fingerprint of the incoming request.
        request_hash = generate_request_hash(request_data)

        # Attempt to claim the request under its authenticated scope.
        record_id = claim_idempotency_key(
            db=db,
            user_id=user_id,
            operation=operation,
            key=key,
            request_hash=request_hash,
        )

        # Evaluate an existing request when the key cannot be claimed.
        if record_id is None:
            existing = get_idempotency_key(
                db=db,
                user_id=user_id,
                operation=operation,
                key=key,
            )

            if existing is None:
                raise RuntimeError(
                    "Idempotency record could not be retrieved"
                )

            # Prevent reuse of a key with different request data.
            if existing.request_hash != request_hash:
                raise IdempotencyConflictError(
                    "Idempotency key was reused with different request data"
                )

            # Permit response replay only for completed operations.
            if existing.status != "completed":
                raise IdempotencyInProgressError(
                    "Request is already being processed"
                )

            # Capture the original response before ending the transaction.
            stored_status = existing.response_status_code
            stored_body = existing.response_body

            if stored_status is None or stored_body is None:
                raise RuntimeError(
                    "Completed idempotency response is missing"
                )

            db.commit()

            return stored_status, stored_body

        # Execute the business operation for a newly claimed request.
        response = business_operation()

        # Serialize the response into JSON-compatible values.
        response_body = response.model_dump(mode="json")

        # Persist the response within the same business transaction.
        complete_idempotency_key(
            db=db,
            record_id=record_id,
            response_status_code=response_status_code,
            response_body=response_body,
        )

        # Commit business changes and idempotency persistence together.
        db.commit()

        return response_status_code, response_body

    except Exception:
        # Roll back all uncommitted changes and propagate the failure.
        db.rollback()
        raise