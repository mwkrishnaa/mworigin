"""add brand creator shortlists

Revision ID: brandcreator005
Revises: brandcreator004
Create Date: 2026-12-21
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "brandcreator005"
down_revision: Union[str, None] = "brandcreator004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "brand_creator_shortlists",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("brand_account_id", sa.String(length=36), sa.ForeignKey("brand_accounts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("creator_id", sa.String(length=36), sa.ForeignKey("creator_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("brand_account_id", "creator_id", name="uq_brand_shortlist_creator"),
    )
    op.create_index(
        "ix_brand_shortlist_account_created",
        "brand_creator_shortlists",
        ["brand_account_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_brand_shortlist_account_created", table_name="brand_creator_shortlists")
    op.drop_table("brand_creator_shortlists")
