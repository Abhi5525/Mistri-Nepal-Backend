"""add direct user profile image relationship

Revision ID: b7c4e2a91d05
Revises: 808a07535cb0
Create Date: 2026-08-07 10:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7c4e2a91d05'
down_revision: Union[str, Sequence[str], None] = '808a07535cb0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "user",
        sa.Column("profile_image_id", sa.String(length=13), nullable=True),
    )
    op.create_foreign_key(
        "fk_user_profile_image_id_file",
        "user",
        "file",
        ["profile_image_id"],
        ["file_id"],
        ondelete="SET NULL",
    )
    # Backfill the direct reference from existing profile image files
    op.execute(
        """
        UPDATE "user" AS u
        SET profile_image_id = f.file_id
        FROM file AS f
        WHERE f.user_id = u.id
          AND f.file_type = 'PROFILE'
          AND u.profile_image_id IS NULL
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("fk_user_profile_image_id_file", "user", type_="foreignkey")
    op.drop_column("user", "profile_image_id")
