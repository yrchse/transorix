"""Define the persistence model for idempotent API operations."""

# Standard type for request processing timestamps.
from datetime import datetime

# SQLAlchemy types and database integrity constraints.
from sqlalchemy import (
    String,
    Integer,
    DateTime,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

# Store structured API responses using PostgreSQL JSONB.
from sqlalchemy.dialects.postgresql import JSONB

# Register the idempotency model in the shared database metadata.
from app.db.base import Base


class IdempotencyKey(Base):
    """Track request identities, processing states and stored responses."""

    __tablename__ = "idempotency_keys"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "operation",
            "key",
            name="uq_idempotency_user_operation_key",
        ),
        CheckConstraint(
            "status IN ('in_progress', 'completed')",
            name="ck_idempotency_valid_status",
        ),
        CheckConstraint(
            "char_length(request_hash) = 64",
            name="ck_idempotency_hash_length",
        ),
        CheckConstraint(
            """
            (
                status = 'in_progress'
                AND response_status_code IS NULL
                AND response_body IS NULL
            )
            OR
            (
                status = 'completed'
                AND response_status_code IS NOT NULL
                AND response_status_code BETWEEN 200 AND 599
                AND response_body IS NOT NULL
            )
            """,
            name="ck_idempotency_response_consistency",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Associate each idempotent operation with its authenticated user.
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    operation: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    key: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
    )

    # Store the SHA-256 fingerprint of the original request.
    request_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        server_default="in_progress",
        nullable=False,
    )

    # Persist the original HTTP response for subsequent request replay.
    response_status_code: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    response_body: Mapped[dict | None] = mapped_column(
        JSONB(none_as_null=True),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )