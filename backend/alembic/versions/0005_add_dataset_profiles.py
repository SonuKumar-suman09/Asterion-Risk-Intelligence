"""Add dataset profile, target definition, and column mapping provenance.

Revision ID: 0005_add_dataset_profiles
Revises: 0004_add_alert_created_by
Create Date: 2026-12-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0005_add_dataset_profiles"
down_revision: Union[str, Sequence[str], None] = "0004_add_alert_created_by"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add multi-dataset provenance and mapping columns to datasets."""
    json_type = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")
    op.add_column(
        "datasets",
        sa.Column(
            "profile_id",
            sa.String(length=64),
            nullable=False,
            server_default="credit_risk_v1",
        ),
    )
    op.add_column(
        "datasets",
        sa.Column("source_name", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "datasets",
        sa.Column("target_column", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "datasets",
        sa.Column("column_mapping", json_type, nullable=False, server_default="{}"),
    )
    op.add_column(
        "datasets",
        sa.Column("profiling_report", json_type, nullable=False, server_default="{}"),
    )


def downgrade() -> None:
    """Remove multi-dataset provenance columns from datasets."""
    op.drop_column("datasets", "profiling_report")
    op.drop_column("datasets", "column_mapping")
    op.drop_column("datasets", "target_column")
    op.drop_column("datasets", "source_name")
    op.drop_column("datasets", "profile_id")
