"""Manage database persistence for idempotent API operations."""

# Provides standard retrieval and update operations.
from sqlalchemy import select, update
from sqlalchemy.orm import Session

# Provides PostgreSQL-specific conflict-aware insertion.
from sqlalchemy.dialects.postgresql import insert

# Provides the idempotency table mapping and integrity constraints.
from app.models.idempotency_key import IdempotencyKey

def claim_idempotency_key(
    db: Session,
    user_id: int,
    operation: str,
    key: str,
    request_hash: str,
) -> int | None:
    """Attempt to claim a unique request without duplicating its key."""

    statement = (
        insert(IdempotencyKey)
        .values(
            user_id=user_id,
            operation=operation,
            key=key,
            request_hash=request_hash,
        )
        .on_conflict_do_nothing(
            index_elements=["user_id", "operation", "key"]
        )
        .returning(IdempotencyKey.id)
    )

    return db.execute(statement).scalar_one_or_none()

def get_idempotency_key(
    db: Session,
    user_id: int,
    operation: str,
    key: str,
) -> IdempotencyKey | None:
    """Retrieve an existing request within its authenticated scope."""

    statement = select(IdempotencyKey).where(
        IdempotencyKey.user_id == user_id,
        IdempotencyKey.operation == operation,
        IdempotencyKey.key == key,
    )

    return db.scalars(statement).one_or_none()

def complete_idempotency_key(
    db: Session,
    record_id: int,
    response_status_code: int,
    response_body: dict,
) -> None:
    """Persist the response of a successfully executed business operation."""

    statement = (
        update(IdempotencyKey)
        .where(
            IdempotencyKey.id == record_id,
            IdempotencyKey.status == "in_progress",
        )
        .values(
            status="completed",
            response_status_code=response_status_code,
            response_body=response_body,
        )
        .returning(IdempotencyKey.id)
    )

    db.execute(statement).scalar_one()