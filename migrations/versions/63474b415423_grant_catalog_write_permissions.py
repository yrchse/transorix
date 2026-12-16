"""grant catalog write permissions

Revision ID: 63474b415423
Revises: 3b25e4153ae7
Create Date: 2026-12-16 19:30:02.482765

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '63474b415423'
down_revision: Union[str, Sequence[str], None] = '3b25e4153ae7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.execute("""
        GRANT INSERT (sku, name, price)
        ON TABLE public.products
        TO transorix_app;
    """)

    op.execute("""
        GRANT UPDATE (name, price, is_active, updated_at)
        ON TABLE public.products
        TO transorix_app;
    """)

    op.execute("""
        GRANT INSERT (product_id)
        ON TABLE public.inventory
        TO transorix_app;
    """)

    op.execute("""
        GRANT USAGE ON SEQUENCE public.products_id_seq
        TO transorix_app;
    """)


def downgrade() -> None:

    op.execute("""
        REVOKE USAGE ON SEQUENCE public.products_id_seq
        FROM transorix_app;
    """)

    op.execute("""
        REVOKE INSERT (product_id)
        ON TABLE public.inventory
        FROM transorix_app;
    """)

    op.execute("""
        REVOKE UPDATE (name, price, is_active, updated_at)
        ON TABLE public.products
        FROM transorix_app;
    """)

    op.execute("""
        REVOKE INSERT (sku, name, price)
        ON TABLE public.products
        FROM transorix_app;
    """)