"""Add created_by ownership column to alerts for IDOR protection.

Revision ID: 0004_add_alert_created_by
Revises: 0003_add_monitoring_snapshots
Create Date: 2026-12-22
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_add_alert_created_by"
down_revision: Union[str, Sequence[str], None] = "0003_add_monitoring_snapshots"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add created_by FK column and index to alerts."""
    op.add_column(
        "alerts",
        sa.Column(
            "created_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_alerts_created_by", "alerts", ["created_by"])


def downgrade() -> None:
    """Remove created_by column from alerts."""
    op.drop_index("ix_alerts_created_by", table_name="alerts")
    op.drop_column("alerts", "created_by")
