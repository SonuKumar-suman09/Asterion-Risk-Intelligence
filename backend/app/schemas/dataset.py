"""Pydantic schemas for dataset upload, quality reports, and previews."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DatasetColumnResponse(BaseModel):
    """Per-column metadata and summary statistics."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    column_name: str
    inferred_dtype: str
    missing_count: int
    unique_count: int
    summary_stats: dict[str, Any]


class DatasetSummaryResponse(BaseModel):
    """Summary metadata for a stored dataset."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    uploaded_by: UUID
    name: str
    filename: str
    row_count: int
    column_count: int
    missing_pct: float
    duplicate_count: int
    invalid_count: int
    quality_report: dict[str, Any]
    schema_version: str
    created_at: datetime


class DatasetDetailResponse(DatasetSummaryResponse):
    """Detailed dataset view including column profiles and row preview."""

    columns: list[DatasetColumnResponse]
    preview_rows: list[dict[str, Any]]
    total_preview_rows: int


class SchemaFieldSpec(BaseModel):
    """Explicit documented credit-risk schema field specification."""

    name: str
    dtype: str
    required: bool
    description: str
    constraints: str
