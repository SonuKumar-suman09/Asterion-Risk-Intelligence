"""Pydantic schemas for dataset upload, quality reports, and previews."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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
    profile_id: str = "credit_risk_v1"
    source_name: str | None = None
    target_column: str | None = None
    column_mapping: dict[str, str] = Field(default_factory=dict)
    profiling_report: dict[str, Any] = Field(default_factory=dict)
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


class DatasetProfileResponse(BaseModel):
    """Metadata and schema rules for a supported dataset profile."""

    profile_id: str
    display_name: str
    source_name: str
    source_url: str
    license_info: str
    version: str
    numeric_features: list[str]
    categorical_features: list[str]
    optional_features: list[str]
    identifier_columns: list[str]
    leakage_columns: list[str]
    target_column: str | None
    positive_labels: list[str]
    negative_labels: list[str]
    excluded_target_labels: list[str]
    known_limitations: str


class DatasetInspectResponse(BaseModel):
    """Schema detection, suggested semantic mappings, and preview for an uploaded CSV."""

    row_count: int
    column_count: int
    duplicate_count: int
    detected_profile_id: str
    detected_profile_name: str
    match_ratio: float
    suggested_target_column: str | None
    suggested_mapping: dict[str, str]
    columns: list[dict[str, Any]]
    leakage_warnings: list[str]
    preview_rows: list[dict[str, Any]]
