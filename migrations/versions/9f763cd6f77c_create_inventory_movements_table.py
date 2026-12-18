"""
Create the inventory movements table.

Establishes inventory movement persistence, integrity constraints,
an index for history retrieval, and restricted database permissions
for append-only movement records.

Revision ID: 9f763cd6f77c
Revises: 63474b415423
Create Date: 2026-12-17 21:52:49.441402
"""

# Type annotations for Alembic revision metadata.
from typing import Sequence, Union

# Database migration operations and schema definitions.
from alembic import op
import sqlalchemy as sa


# Revision metadata used by Alembic to maintain migration history.
revision: str = "9f763cd6f77c"
down_revision: Union[str, Sequence[str], None] = "63474b415423"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create inventory movement persistence and grant runtime access."""

    # Create the movement table with referential and data integrity constraints.
    op.create_table(
        "inventory_movements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("product_id", sa.Integer(), nullable=False),
        sa.Column("actor_user_id", sa.Integer(), nullable=False),
        sa.Column("movement_type", sa.String(length=30), nullable=False),
        sa.Column("quantity_delta", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "movement_type IN ('restock')",
            name="ck_inventory_movements_valid_type",
        ),
        sa.CheckConstraint(
            "quantity_delta > 0",
            name="ck_inventory_movements_positive_delta",
        ),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["product_id"],
            ["products.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    # Index product identifiers for efficient movement history retrieval.
    op.create_index(
        op.f("ix_inventory_movements_product_id"),
        "inventory_movements",
        ["product_id"],
        unique=False,
    )

    # Remove default direct privileges before granting restricted access.
    op.execute("""
        REVOKE ALL PRIVILEGES
        ON TABLE public.inventory_movements
        FROM PUBLIC, transorix_app;
    """)

    op.execute("""
        REVOKE ALL PRIVILEGES
        ON SEQUENCE public.inventory_movements_id_seq
        FROM PUBLIC, transorix_app;
    """)

    # Allow the runtime role to retrieve movement records.
    op.execute("""
        GRANT SELECT
        ON TABLE public.inventory_movements
        TO transorix_app;
    """)

    # Restrict insertion to application-managed movement attributes.
    op.execute("""
        GRANT INSERT (
            product_id,
            actor_user_id,
            movement_type,
            quantity_delta
        )
        ON TABLE public.inventory_movements
        TO transorix_app;
    """)

    # Allow PostgreSQL to generate movement identifiers.
    op.execute("""
        GRANT USAGE
        ON SEQUENCE public.inventory_movements_id_seq
        TO transorix_app;
    """)


def downgrade() -> None:
    """Revoke runtime access and remove inventory movement persistence."""

    # Revoke privileges granted during the upgrade.
    op.execute("""
        REVOKE USAGE
        ON SEQUENCE public.inventory_movements_id_seq
        FROM transorix_app;
    """)

    op.execute("""
        REVOKE INSERT (
            product_id,
            actor_user_id,
            movement_type,
            quantity_delta
        )
        ON TABLE public.inventory_movements
        FROM transorix_app;
    """)

    op.execute("""
        REVOKE SELECT
        ON TABLE public.inventory_movements
        FROM transorix_app;
    """)

    # Remove the index and its associated table.
    op.drop_index(
        op.f("ix_inventory_movements_product_id"),
        table_name="inventory_movements",
    )

    op.drop_table("inventory_movements")