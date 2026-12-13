
"""add processed events table

Revision ID: a8f3c2d91b40
Revises: 5b7570e91982
Create Date: 2026-12-13
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# Revision identifiers used by Alembic.
revision: str = "a8f3c2d91b40"
down_revision: Union[str, Sequence[str], None] = "5b7570e91982"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the table used to track successfully processed events."""

    op.create_table(
        "processed_events",
        sa.Column(
            "event_id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("event_id"),
    )


def downgrade() -> None:
    """Remove the processed events table."""

    op.drop_table("processed_events")
