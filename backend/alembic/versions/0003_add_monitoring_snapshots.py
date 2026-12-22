"""Add monitoring_snapshots table for historical drift tracking.

Revision ID: 0003_add_monitoring_snapshots
Revises: 0002_add_calibration_report
Create Date: 2026-12-22
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_add_monitoring_snapshots"
down_revision: Union[str, Sequence[str], None] = "0002_add_calibration_report"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    """Create monitoring_snapshots table."""
    op.create_table(
        "monitoring_snapshots",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "created_by",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "reference_dataset_version",
            sa.String(100),
            nullable=False,
            server_default="credit_risk_v1",
        ),
        sa.Column("reference_row_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("current_sample_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("overall_psi", sa.Float(), nullable=True),
        sa.Column("overall_status", sa.String(50), nullable=False),
        sa.Column("verified_outcome_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("verified_roc_auc", sa.Float(), nullable=True),
        sa.Column("feature_psi_summary", json_type, nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_monitoring_snapshots_recorded_at",
        "monitoring_snapshots",
        ["recorded_at"],
    )


def downgrade() -> None:
    """Drop monitoring_snapshots table."""
    op.drop_table("monitoring_snapshots")
