"""CSV validation, schema mapping, data quality analysis, and persistence."""

from __future__ import annotations

import io
import sys
import uuid
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import Dataset, DatasetColumn, User
from app.services.storage import get_storage_backend

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from ml.datasets import (  # noqa: E402
    confirm_and_validate_dataset,
    get_dataset_profile,
    inspect_csv_bytes,
    list_dataset_profiles,
)

ALLOWED_CONTENT_TYPES = {
    "text/csv",
    "application/csv",
    "application/vnd.ms-excel",
    "text/plain",
    "application/octet-stream",
}

CREDIT_RISK_SCHEMA_V1: list[dict[str, Any]] = [
    {
        "name": "person_age",
        "dtype": "int/float",
        "required": True,
        "description": "Applicant age in years",
        "constraints": "18 <= value <= 100",
    },
    {
        "name": "person_income",
        "dtype": "float",
        "required": True,
        "description": "Annual income in INR (₹)",
        "constraints": "value > 0",
    },
    {
        "name": "person_home_ownership",
        "dtype": "category",
        "required": True,
        "description": "Home ownership status (RENT, OWN, MORTGAGE, OTHER)",
        "constraints": "non-empty string",
    },
    {
        "name": "person_emp_length",
        "dtype": "float",
        "required": True,
        "description": "Employment length in years",
        "constraints": "0 <= value <= 70",
    },
    {
        "name": "loan_intent",
        "dtype": "category",
        "required": True,
        "description": "Loan purpose (EDUCATION, MEDICAL, VENTURE, PERSONAL, DEBTCONSOLIDATION, HOMEIMPROVEMENT)",
        "constraints": "non-empty string",
    },
    {
        "name": "loan_grade",
        "dtype": "category",
        "required": True,
        "description": "Assigned loan grade (A–G)",
        "constraints": "non-empty string",
    },
    {
        "name": "loan_amnt",
        "dtype": "float",
        "required": True,
        "description": "Requested loan principal amount",
        "constraints": "value > 0",
    },
    {
        "name": "loan_int_rate",
        "dtype": "float",
        "required": True,
        "description": "Annual interest rate (%)",
        "constraints": "0 <= value <= 100",
    },
    {
        "name": "loan_percent_income",
        "dtype": "float",
        "required": True,
        "description": "Loan amount as a fraction of annual income",
        "constraints": "0 <= value <= 1",
    },
    {
        "name": "cb_person_default_on_file",
        "dtype": "category",
        "required": True,
        "description": "Historical default on file (Y / N)",
        "constraints": "Y or N",
    },
    {
        "name": "cb_person_cred_hist_length",
        "dtype": "int/float",
        "required": True,
        "description": "Credit history length in years",
        "constraints": "0 <= value <= 80",
    },
    {
        "name": "loan_status",
        "dtype": "int (0/1)",
        "required": False,
        "description": "Verified default label (0 = non-default, 1 = default)",
        "constraints": "0 or 1 when present",
    },
]

REQUIRED_COLUMNS = {
    spec["name"] for spec in CREDIT_RISK_SCHEMA_V1 if spec["required"]
}


def _safe_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    return round(float(value), 4)


def _detect_invalid_rows(df: pd.DataFrame) -> tuple[int, dict[str, int]]:
    """Count rows violating domain constraints and return per-rule counts."""
    rule_counts: dict[str, int] = {}
    invalid_mask = pd.Series(False, index=df.index)

    checks: list[tuple[str, pd.Series]] = []

    if "person_age" in df.columns:
        age = pd.to_numeric(df["person_age"], errors="coerce")
        checks.append(("age_out_of_range", (age < 18) | (age > 100)))
    if "person_income" in df.columns:
        inc = pd.to_numeric(df["person_income"], errors="coerce")
        checks.append(("non_positive_income", inc <= 0))
    if "person_emp_length" in df.columns:
        emp = pd.to_numeric(df["person_emp_length"], errors="coerce")
        checks.append(("invalid_emp_length", (emp < 0) | (emp > 70)))
    if "loan_amnt" in df.columns:
        amt = pd.to_numeric(df["loan_amnt"], errors="coerce")
        checks.append(("non_positive_loan_amnt", amt <= 0))
    if "loan_int_rate" in df.columns:
        rate = pd.to_numeric(df["loan_int_rate"], errors="coerce")
        checks.append(("invalid_interest_rate", (rate < 0) | (rate > 100)))
    if "loan_percent_income" in df.columns:
        pct = pd.to_numeric(df["loan_percent_income"], errors="coerce")
        checks.append(("invalid_loan_percent_income", (pct < 0) | (pct > 1)))
    if "loan_status" in df.columns:
        st = pd.to_numeric(df["loan_status"], errors="coerce")
        valid_status = st.isna() | st.isin([0, 1])
        checks.append(("invalid_loan_status", ~valid_status))

    for rule_name, mask in checks:
        clean_mask = mask.fillna(False)
        count = int(clean_mask.sum())
        if count > 0:
            rule_counts[rule_name] = count
        invalid_mask = invalid_mask | clean_mask

    return int(invalid_mask.sum()), rule_counts


def _build_column_profiles(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Compute dtype, missing counts, unique counts, and summary stats per column."""
    profiles: list[dict[str, Any]] = []
    for col in df.columns:
        series = df[col]
        missing_count = int(series.isna().sum())
        unique_count = int(series.nunique(dropna=True))
        stats: dict[str, Any] = {}

        if pd.api.types.is_numeric_dtype(series):
            non_null = series.dropna()
            if len(non_null) > 0:
                stats = {
                    "min": _safe_float(non_null.min()),
                    "max": _safe_float(non_null.max()),
                    "mean": _safe_float(non_null.mean()),
                    "median": _safe_float(non_null.median()),
                    "std": _safe_float(non_null.std()) if len(non_null) > 1 else 0.0,
                }
        else:
            top_values = series.dropna().astype(str).value_counts().head(5).to_dict()
            stats = {"top_values": {str(k): int(v) for k, v in top_values.items()}}

        profiles.append(
            {
                "column_name": str(col),
                "inferred_dtype": str(series.dtype),
                "missing_count": missing_count,
                "unique_count": unique_count,
                "summary_stats": stats,
            }
        )
    return profiles


async def inspect_uploaded_csv(*, file: UploadFile) -> dict[str, Any]:
    """Inspect an uploaded CSV for schema detection, mapping suggestions, and preview."""
    filename = Path(file.filename or "").name
    if not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .csv files are supported.",
        )
    raw_bytes = await file.read()
    try:
        return inspect_csv_bytes(raw_bytes)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to parse CSV file. Verify delimiter and header formatting.",
        ) from exc


async def validate_and_ingest_csv(
    *,
    file: UploadFile,
    dataset_name: str | None,
    user: User,
    db: Session,
    profile_id: str = "credit_risk_v1",
    column_mapping: dict[str, str] | None = None,
    target_column: str | None = None,
) -> Dataset:
    """Validate uploaded CSV file, compute data quality report, and persist to DB."""
    filename = Path(file.filename or "").name

    if not filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only .csv files are supported.",
        )

    if file.content_type and file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file content type: {file.content_type}",
        )

    raw_bytes = await file.read()
    return ingest_csv_bytes(
        raw_bytes=raw_bytes,
        filename=filename,
        dataset_name=dataset_name,
        user=user,
        db=db,
        profile_id=profile_id,
        column_mapping=column_mapping,
        target_column=target_column,
    )


def ingest_csv_bytes(
    *,
    raw_bytes: bytes,
    filename: str,
    dataset_name: str | None,
    user: User,
    db: Session,
    profile_id: str = "credit_risk_v1",
    column_mapping: dict[str, str] | None = None,
    target_column: str | None = None,
) -> Dataset:
    """Synchronously validate CSV bytes, compute data quality report, and persist to DB."""
    settings = get_settings()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded CSV file is empty.",
        )
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.max_upload_mb} MB.",
        )

    try:
        text_stream = io.StringIO(raw_bytes.decode("utf-8-sig"))
        df = pd.read_csv(text_stream)
    except UnicodeDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file must be UTF-8 encoded.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to parse CSV file. Verify delimiter and header formatting.",
        ) from exc

    if df.empty or len(df.columns) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV contains no data rows.",
        )

    df.columns = [str(c).strip() for c in df.columns]

    try:
        profile = get_dataset_profile(profile_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported dataset profile: {profile_id}",
        ) from exc

    if profile_id == "credit_risk_v1" and not column_mapping:
        missing_required = sorted(REQUIRED_COLUMNS - set(df.columns))
        if missing_required:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "Invalid Dataset Format: Missing required credit-risk schema columns ("
                    + ", ".join(missing_required)
                    + "). Please verify your CSV headers against the Credit Risk Schema."
                ),
            )
    profiling = confirm_and_validate_dataset(
        df,
        profile_id=profile_id,
        column_mapping=column_mapping,
        target_column=target_column,
    )
    if not profiling["is_compatible_with_profile"]:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Invalid Dataset Format for {profile.display_name}: missing mapped fields ("
                + ", ".join(profiling["missing_required_fields"])
                + ")."
            ),
        )

    row_count = int(len(df))
    col_count = int(len(df.columns))
    total_cells = row_count * col_count
    total_missing = int(df.isna().sum().sum())
    missing_pct = round((total_missing / total_cells) * 100, 2) if total_cells else 0.0
    duplicate_count = int(df.duplicated().sum())
    invalid_count, invalid_rules = (
        _detect_invalid_rows(df) if profile_id == "credit_risk_v1" and not column_mapping else (0, {})
    )
    column_profiles = _build_column_profiles(df)

    missing_by_column = {
        p["column_name"]: p["missing_count"]
        for p in column_profiles
        if p["missing_count"] > 0
    }

    resolved_target = profiling.get("target_column")
    quality_report: dict[str, Any] = {
        "total_rows": row_count,
        "total_columns": col_count,
        "total_missing_cells": total_missing,
        "missing_pct": missing_pct,
        "missing_by_column": missing_by_column,
        "duplicate_count": duplicate_count,
        "invalid_count": invalid_count,
        "invalid_rules": invalid_rules,
        "has_target_label": bool(resolved_target and resolved_target in df.columns),
    }

    storage = get_storage_backend()
    dataset_id = uuid.uuid4()
    storage_ref = storage.put_bytes(f"{dataset_id}.csv", raw_bytes)

    dataset = Dataset(
        id=dataset_id,
        uploaded_by=user.id,
        name=(dataset_name or Path(filename).stem).strip()[:255],
        filename=filename[:255],
        file_path=storage_ref,
        row_count=row_count,
        column_count=col_count,
        missing_pct=missing_pct,
        duplicate_count=duplicate_count,
        invalid_count=invalid_count,
        quality_report=quality_report,
        schema_version=profile_id,
        profile_id=profile_id,
        source_name=profile.source_name,
        target_column=resolved_target,
        column_mapping=profiling.get("resolved_mapping", {}),
        profiling_report=profiling,
    )
    db.add(dataset)
    db.flush()

    for prof in column_profiles:
        db.add(
            DatasetColumn(
                dataset_id=dataset.id,
                column_name=prof["column_name"],
                inferred_dtype=prof["inferred_dtype"],
                missing_count=prof["missing_count"],
                unique_count=prof["unique_count"],
                summary_stats=prof["summary_stats"],
            )
        )

    db.commit()
    db.refresh(dataset)
    return dataset


def read_dataset_preview(
    dataset: Dataset, *, offset: int = 0, limit: int = 25
) -> tuple[list[dict[str, Any]], int]:
    """Read a paginated preview of rows from the configured storage backend."""
    storage = get_storage_backend()
    if not storage.exists(dataset.file_path):
        return [], 0

    raw_bytes = storage.get_bytes(dataset.file_path)
    df = pd.read_csv(io.BytesIO(raw_bytes))
    total = int(len(df))
    sliced = df.iloc[offset : offset + limit]
    # Replace NaN/NaT with None so JSON serialization is strictly valid
    records = (
        sliced.astype(object)
        .where(pd.notnull(sliced), None)
        .to_dict(orient="records")
    )
    return records, total


def list_accessible_datasets(db: Session, user: User) -> list[Dataset]:
    """Return datasets visible to the user (all for admin, own for analyst)."""
    stmt = select(Dataset).order_by(Dataset.created_at.desc())
    if user.role != "admin":
        stmt = stmt.where(Dataset.uploaded_by == user.id)
    return list(db.scalars(stmt).all())
