"""Add calibration_report column to model_versions.

Revision ID: 0002_add_calibration_report
Revises: 0001_initial_schema
Create Date: 2026-12-22
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_add_calibration_report"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    """Add calibration_report JSON column to model_versions."""
    op.add_column(
        "model_versions",
        sa.Column(
            "calibration_report",
            json_type,
            nullable=False,
            server_default="{}",
        ),
    )


def downgrade() -> None:
    """Remove calibration_report column from model_versions."""
    op.drop_column("model_versions", "calibration_report")
