"""add Instagram channel inbox records

Revision ID: channel001
Revises: commerce004
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "channel001"
down_revision: Union[str, None] = "commerce004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "instagram_connections",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("seller_id", sa.String(length=36), sa.ForeignKey("sellers.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("instagram_account_id", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("page_id", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("username", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("scopes", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("token_ciphertext", sa.Text(), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="pending_credentials"),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("last_error", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("connected_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_instagram_connections_account", "instagram_connections", ["instagram_account_id", "status"])
    op.create_index("ix_instagram_connections_page", "instagram_connections", ["page_id", "status"])

    op.create_table(
        "crm_channel_identities",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("seller_id", sa.String(length=36), sa.ForeignKey("sellers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("customer_id", sa.String(length=36), sa.ForeignKey("crm_customers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider", sa.String(length=30), nullable=False),
        sa.Column("external_user_id", sa.String(length=200), nullable=False),
        sa.Column("username", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("seller_id", "provider", "external_user_id", name="uq_crm_channel_identity"),
    )
    op.create_index("ix_crm_channel_customer", "crm_channel_identities", ["seller_id", "customer_id"])

    op.create_table(
        "channel_conversations",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("seller_id", sa.String(length=36), sa.ForeignKey("sellers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("customer_id", sa.String(length=36), sa.ForeignKey("crm_customers.id", ondelete="SET NULL")),
        sa.Column("provider", sa.String(length=30), nullable=False),
        sa.Column("external_thread_id", sa.String(length=200), nullable=False),
        sa.Column("participant_external_id", sa.String(length=200), nullable=False),
        sa.Column("participant_name", sa.String(length=100), nullable=False, server_default=""),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="open"),
        sa.Column("unread_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_message_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("seller_id", "provider", "external_thread_id", name="uq_channel_conversation"),
    )
    op.create_index("ix_channel_conversations_seller_status", "channel_conversations", ["seller_id", "status", "last_message_at"])

    op.create_table(
        "channel_messages",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("conversation_id", sa.String(length=36), sa.ForeignKey("channel_conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("provider_message_id", sa.String(length=200), nullable=False, unique=True),
        sa.Column("direction", sa.String(length=20), nullable=False),
        sa.Column("sender_external_id", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("recipient_external_id", sa.String(length=200), nullable=False, server_default=""),
        sa.Column("body", sa.Text(), nullable=False, server_default=""),
        sa.Column("media", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="received"),
        sa.Column("raw_event", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("provider_timestamp", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_channel_messages_conversation", "channel_messages", ["conversation_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_channel_messages_conversation", table_name="channel_messages")
    op.drop_table("channel_messages")
    op.drop_index("ix_channel_conversations_seller_status", table_name="channel_conversations")
    op.drop_table("channel_conversations")
    op.drop_index("ix_crm_channel_customer", table_name="crm_channel_identities")
    op.drop_table("crm_channel_identities")
    op.drop_index("ix_instagram_connections_page", table_name="instagram_connections")
    op.drop_index("ix_instagram_connections_account", table_name="instagram_connections")
    op.drop_table("instagram_connections")
