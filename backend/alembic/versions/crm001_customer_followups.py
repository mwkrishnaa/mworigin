"""add CRM customer identities and follow-up tasks

Revision ID: crm001
Revises: brandcreator007
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "crm001"
down_revision: Union[str, None] = "brandcreator007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "crm_customers",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("seller_id", sa.String(length=36), sa.ForeignKey("sellers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("customer_user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("name", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("email", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("phone", sa.String(length=20), nullable=False, server_default=""),
        sa.Column("company", sa.String(length=160), nullable=False, server_default=""),
        sa.Column("channel", sa.String(length=30), nullable=False, server_default="marketplace"),
        sa.Column("lead_status", sa.String(length=30), nullable=False, server_default="new"),
        sa.Column("source_lead_id", sa.String(length=36), sa.ForeignKey("integration_leads.id", ondelete="SET NULL")),
        sa.Column("merged_into_id", sa.String(length=36), sa.ForeignKey("crm_customers.id", ondelete="SET NULL")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_crm_customers_seller_status", "crm_customers", ["seller_id", "lead_status"])
    op.create_index("ix_crm_customers_seller_email", "crm_customers", ["seller_id", "email"])
    op.create_index("ix_crm_customers_seller_phone", "crm_customers", ["seller_id", "phone"])
    op.create_index("ix_crm_customers_seller_user", "crm_customers", ["seller_id", "customer_user_id"])

    op.create_table(
        "crm_follow_ups",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("seller_id", sa.String(length=36), sa.ForeignKey("sellers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("customer_id", sa.String(length=36), sa.ForeignKey("crm_customers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("enquiry_id", sa.String(length=36), sa.ForeignKey("enquiries.id", ondelete="SET NULL")),
        sa.Column("order_id", sa.String(length=36), sa.ForeignKey("orders.id", ondelete="SET NULL")),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("note", sa.Text(), nullable=False, server_default=""),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("assigned_user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_crm_followups_seller_due", "crm_follow_ups", ["seller_id", "due_at", "status"])
    op.create_index("ix_crm_followups_customer", "crm_follow_ups", ["customer_id", "due_at"])


def downgrade() -> None:
    op.drop_index("ix_crm_followups_customer", table_name="crm_follow_ups")
    op.drop_index("ix_crm_followups_seller_due", table_name="crm_follow_ups")
    op.drop_table("crm_follow_ups")
    op.drop_index("ix_crm_customers_seller_user", table_name="crm_customers")
    op.drop_index("ix_crm_customers_seller_phone", table_name="crm_customers")
    op.drop_index("ix_crm_customers_seller_email", table_name="crm_customers")
    op.drop_index("ix_crm_customers_seller_status", table_name="crm_customers")
    op.drop_table("crm_customers")
