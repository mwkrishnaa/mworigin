"""add creator-controlled analytics sharing and Meta metric snapshots

Revision ID: brandcreator007
Revises: brandcreator006
Create Date: 2026-12-21
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "brandcreator007"
down_revision: Union[str, None] = "brandcreator006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("creator_profiles") as batch_op:
        batch_op.add_column(sa.Column(
            "analytics_sharing_enabled", sa.Boolean(), nullable=False, server_default=sa.false()
        ))
        batch_op.add_column(sa.Column("analytics_sharing_updated_at", sa.DateTime(timezone=True)))

    with op.batch_alter_table("creator_social_connections") as batch_op:
        batch_op.add_column(sa.Column("last_synced_at", sa.DateTime(timezone=True)))
        batch_op.add_column(sa.Column(
            "last_sync_status", sa.String(length=20), nullable=False, server_default="never"
        ))
        batch_op.add_column(sa.Column(
            "last_sync_error", sa.String(length=80), nullable=False, server_default=""
        ))

    op.create_table(
        "creator_metric_snapshots",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column(
            "creator_profile_id", sa.String(length=36),
            sa.ForeignKey("creator_profiles.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column(
            "social_connection_id", sa.String(length=36),
            sa.ForeignKey("creator_social_connections.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("metric", sa.String(length=100), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("source", sa.String(length=30), nullable=False, server_default="meta_api"),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_creator_metrics_profile_metric_time",
        "creator_metric_snapshots",
        ["creator_profile_id", "metric", "captured_at"],
    )
    op.create_index(
        "ix_creator_metrics_connection_time",
        "creator_metric_snapshots",
        ["social_connection_id", "captured_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_creator_metrics_connection_time", table_name="creator_metric_snapshots")
    op.drop_index("ix_creator_metrics_profile_metric_time", table_name="creator_metric_snapshots")
    op.drop_table("creator_metric_snapshots")

    with op.batch_alter_table("creator_social_connections") as batch_op:
        batch_op.drop_column("last_sync_error")
        batch_op.drop_column("last_sync_status")
        batch_op.drop_column("last_synced_at")

    with op.batch_alter_table("creator_profiles") as batch_op:
        batch_op.drop_column("analytics_sharing_updated_at")
        batch_op.drop_column("analytics_sharing_enabled")
