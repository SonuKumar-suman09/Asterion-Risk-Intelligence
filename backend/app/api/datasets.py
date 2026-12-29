"""Dataset upload, inspection, preview, and deletion endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.seed_demo import seed_sample_portfolio_for_user
from app.models.entities import Dataset, DatasetColumn, User
from app.schemas.dataset import (
    DatasetColumnResponse,
    DatasetDetailResponse,
    DatasetSummaryResponse,
    SchemaFieldSpec,
)
from app.services.audit import record_audit_log
from app.services.dataset_service import (
    CREDIT_RISK_SCHEMA_V1,
    list_accessible_datasets,
    read_dataset_preview,
    validate_and_ingest_csv,
)
from app.services.storage import get_storage_backend

router = APIRouter(prefix="/datasets", tags=["Datasets"])


def _get_authorized_dataset(
    dataset_id: UUID, user: User, db: Session
) -> Dataset:
    dataset = db.get(Dataset, dataset_id)
    if dataset is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found.",
        )
    if user.role != "admin" and dataset.uploaded_by != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this dataset.",
        )
    return dataset


@router.get("/schema", response_model=list[SchemaFieldSpec])
def get_credit_risk_schema(
    _user: User = Depends(get_current_user),
) -> list[SchemaFieldSpec]:
    """Return the documented credit-risk CSV schema mapping."""
    return [SchemaFieldSpec(**spec) for spec in CREDIT_RISK_SCHEMA_V1]


@router.post(
    "/upload",
    response_model=DatasetSummaryResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str | None = Form(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetSummaryResponse:
    """Upload and validate a CSV dataset and generate a data quality report."""
    dataset = await validate_and_ingest_csv(
        file=file,
        dataset_name=name,
        user=current_user,
        db=db,
    )
    record_audit_log(
        db,
        action="dataset.upload",
        resource_type="dataset",
        user_id=current_user.id,
        resource_id=str(dataset.id),
        details={
            "filename": dataset.filename,
            "row_count": dataset.row_count,
            "missing_pct": dataset.missing_pct,
        },
    )
    return DatasetSummaryResponse.model_validate(dataset)


@router.post(
    "/sample",
    response_model=DatasetSummaryResponse,
    status_code=status.HTTP_201_CREATED,
)
def load_sample_dataset(
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetSummaryResponse:
    """Load the bundled 120-row credit-risk sample dataset idempotently and score it."""
    dataset, already_existed = seed_sample_portfolio_for_user(db, current_user)
    if already_existed:
        response.status_code = status.HTTP_200_OK
    else:
        record_audit_log(
            db,
            action="dataset.sample_load",
            resource_type="dataset",
            user_id=current_user.id,
            resource_id=str(dataset.id),
            details={
                "filename": dataset.filename,
                "row_count": dataset.row_count,
                "missing_pct": dataset.missing_pct,
            },
        )
    return DatasetSummaryResponse.model_validate(dataset)


@router.get("", response_model=list[DatasetSummaryResponse])
def list_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DatasetSummaryResponse]:
    """List uploaded datasets accessible to the current user."""
    datasets = list_accessible_datasets(db, current_user)
    return [DatasetSummaryResponse.model_validate(d) for d in datasets]


@router.get("/{dataset_id}", response_model=DatasetDetailResponse)
def get_dataset_detail(
    dataset_id: UUID,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DatasetDetailResponse:
    """Return dataset quality report, column profiles, and paginated row preview."""
    dataset = _get_authorized_dataset(dataset_id, current_user, db)
    columns = db.scalars(
        select(DatasetColumn).where(DatasetColumn.dataset_id == dataset.id)
    ).all()
    preview_rows, total_rows = read_dataset_preview(
        dataset, offset=offset, limit=limit
    )

    summary = DatasetSummaryResponse.model_validate(dataset)
    return DatasetDetailResponse(
        **summary.model_dump(),
        columns=[DatasetColumnResponse.model_validate(c) for c in columns],
        preview_rows=preview_rows,
        total_preview_rows=total_rows,
    )


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dataset(
    dataset_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete a dataset record and its stored CSV file (owner or admin)."""
    dataset = _get_authorized_dataset(dataset_id, current_user, db)
    storage_ref = dataset.file_path
    dataset_name = dataset.name
    db.delete(dataset)
    db.commit()

    get_storage_backend().delete(storage_ref)

    record_audit_log(
        db,
        action="dataset.delete",
        resource_type="dataset",
        user_id=current_user.id,
        resource_id=str(dataset_id),
        details={"name": dataset_name},
    )
