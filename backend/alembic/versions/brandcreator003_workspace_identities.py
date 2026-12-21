"""add distinct Brand and Creator workspace identities

Revision ID: brandcreator003
Revises: collab002
Create Date: 2026-12-21
"""
import re
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "brandcreator003"
down_revision: Union[str, None] = "collab002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(
            sa.Column("account_type", sa.String(length=20), nullable=False, server_default="customer")
        )
    with op.batch_alter_table("creator_profiles") as batch_op:
        batch_op.add_column(
            sa.Column("username", sa.String(length=32), nullable=False, server_default="")
        )

    connection = op.get_bind()
    profiles = connection.execute(
        sa.text("SELECT id, user_id, display_name FROM creator_profiles")
    ).mappings().all()
    for profile in profiles:
        base = re.sub(r"[^a-z0-9._-]+", "-", profile["display_name"].lower()).strip("-._")
        username = f"{(base or 'creator')[:23]}-{profile['id'][:6]}"
        connection.execute(
            sa.text("UPDATE creator_profiles SET username = :username WHERE id = :id"),
            {"username": username, "id": profile["id"]},
        )

    connection.execute(sa.text(
        "UPDATE users SET account_type = 'creator' "
        "WHERE id IN (SELECT user_id FROM creator_profiles)"
    ))
    connection.execute(sa.text(
        "UPDATE users SET account_type = 'brand' "
        "WHERE role = 'customer' AND account_type = 'customer' "
        "AND id IN (SELECT user_id FROM brand_memberships WHERE status = 'active')"
    ))
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column("account_type", server_default=None)
    with op.batch_alter_table("creator_profiles") as batch_op:
        batch_op.alter_column("username", server_default=None)
    op.create_index("ix_creator_profiles_username", "creator_profiles", ["username"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_creator_profiles_username", table_name="creator_profiles")
    with op.batch_alter_table("creator_profiles") as batch_op:
        batch_op.drop_column("username")
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("account_type")
