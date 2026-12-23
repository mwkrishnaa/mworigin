"""expand Brand and Creator workspace profiles

Revision ID: brandcreator006
Revises: brandcreator005
Create Date: 2026-12-21
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "brandcreator006"
down_revision: Union[str, None] = "brandcreator005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("brand_accounts") as batch_op:
        batch_op.add_column(sa.Column("state", sa.String(length=100), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("country", sa.String(length=100), nullable=False, server_default="India"))
        batch_op.add_column(sa.Column("phone", sa.String(length=20), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("category", sa.String(length=120), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("logo_path", sa.String(length=300), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("onboarding_completed", sa.Boolean(), nullable=False, server_default=sa.false()))

    with op.batch_alter_table("creator_profiles") as batch_op:
        batch_op.add_column(sa.Column("state", sa.String(length=100), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("country", sa.String(length=100), nullable=False, server_default="India"))
        batch_op.add_column(sa.Column("phone", sa.String(length=20), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("languages", sa.JSON(), nullable=False, server_default="[]"))
        batch_op.add_column(sa.Column("interests", sa.JSON(), nullable=False, server_default="[]"))
        batch_op.add_column(sa.Column("profile_image_path", sa.String(length=300), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("website_url", sa.String(length=500), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("availability", sa.String(length=30), nullable=False, server_default="available"))
        batch_op.add_column(sa.Column("onboarding_completed", sa.Boolean(), nullable=False, server_default=sa.false()))

    with op.batch_alter_table("brand_campaigns") as batch_op:
        batch_op.add_column(sa.Column("target_state", sa.String(length=100), nullable=False, server_default=""))
        batch_op.add_column(sa.Column("target_country", sa.String(length=100), nullable=False, server_default="India"))
        batch_op.add_column(sa.Column("target_languages", sa.JSON(), nullable=False, server_default="[]"))
        batch_op.add_column(sa.Column("target_age_groups", sa.JSON(), nullable=False, server_default="[]"))
        batch_op.add_column(sa.Column("deliverables", sa.JSON(), nullable=False, server_default="[]"))


def downgrade() -> None:
    with op.batch_alter_table("brand_campaigns") as batch_op:
        batch_op.drop_column("deliverables")
        batch_op.drop_column("target_age_groups")
        batch_op.drop_column("target_languages")
        batch_op.drop_column("target_country")
        batch_op.drop_column("target_state")

    with op.batch_alter_table("creator_profiles") as batch_op:
        batch_op.drop_column("onboarding_completed")
        batch_op.drop_column("availability")
        batch_op.drop_column("website_url")
        batch_op.drop_column("profile_image_path")
        batch_op.drop_column("interests")
        batch_op.drop_column("languages")
        batch_op.drop_column("phone")
        batch_op.drop_column("country")
        batch_op.drop_column("state")

    with op.batch_alter_table("brand_accounts") as batch_op:
        batch_op.drop_column("onboarding_completed")
        batch_op.drop_column("logo_path")
        batch_op.drop_column("category")
        batch_op.drop_column("phone")
        batch_op.drop_column("country")
        batch_op.drop_column("state")
