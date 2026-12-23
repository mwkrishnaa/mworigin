"""add central order attribution metadata

Revision ID: commerce004
Revises: crm001
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "commerce004"
down_revision: Union[str, None] = "crm001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("orders") as batch_op:
        batch_op.add_column(sa.Column("attribution", sa.JSON(), nullable=False, server_default="{}"))
        batch_op.add_column(sa.Column("idempotency_key", sa.String(length=80), nullable=False, server_default=""))

    op.create_index("ix_orders_idempotency", "orders", ["seller_id", "idempotency_key"])


def downgrade() -> None:
    op.drop_index("ix_orders_idempotency", table_name="orders")
    with op.batch_alter_table("orders") as batch_op:
        batch_op.drop_column("idempotency_key")
        batch_op.drop_column("attribution")
