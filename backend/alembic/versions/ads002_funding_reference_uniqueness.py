"""Prevent duplicate manual advertising funding reconciliation."""

from alembic import op
import sqlalchemy as sa


revision = "ads002"
down_revision = "ads001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "uq_ad_budget_manual_funding_ref",
        "ad_budget_entries",
        ["payment_source", "payment_reference"],
        unique=True,
        sqlite_where=sa.text(
            "entry_type = 'funding' AND payment_reference <> ''"
        ),
        postgresql_where=sa.text(
            "entry_type = 'funding' AND payment_reference <> ''"
        ),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_ad_budget_manual_funding_ref",
        table_name="ad_budget_entries",
    )
