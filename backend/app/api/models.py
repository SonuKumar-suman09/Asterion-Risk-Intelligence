"""Model Registry REST API endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.core.database import get_db
from app.models.entities import User
from app.schemas.model_registry import ModelVersionResponse
from app.services.audit import record_audit_log
from app.services.model_registry import (
    activate_model_version,
    get_active_model,
    list_registered_models,
    sync_manifest_to_db,
)

router = APIRouter(prefix="/models", tags=["Model Registry"])


@router.get("", response_model=list[ModelVersionResponse])
def get_models(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ModelVersionResponse]:
    """List all registered ML model versions and their evaluation metrics."""
    models = list_registered_models(db)
    if not models:
        # Auto-sync if training manifest already exists on disk
        try:
            models = sync_manifest_to_db(db)
        except HTTPException:
            models = []
    return [ModelVersionResponse.model_validate(m) for m in models]


@router.get("/active", response_model=ModelVersionResponse)
def get_active(
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModelVersionResponse:
    """Return the currently active production model version."""
    active = get_active_model(db)
    if active is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active model registered.",
        )
    return ModelVersionResponse.model_validate(active)


@router.post("/sync", response_model=list[ModelVersionResponse])
def sync_models(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[ModelVersionResponse]:
    """Sync trained model artifacts and metrics from registry_manifest.json (Admin)."""
    models = sync_manifest_to_db(db)
    record_audit_log(
        db,
        action="model.sync",
        resource_type="model_version",
        user_id=admin.id,
        details={"synced_count": len(models)},
    )
    return [ModelVersionResponse.model_validate(m) for m in models]


@router.post("/{model_id}/activate", response_model=ModelVersionResponse)
def activate_model(
    model_id: UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ModelVersionResponse:
    """Activate a specific registered model version (Admin)."""
    activated = activate_model_version(db, model_id)
    record_audit_log(
        db,
        action="model.activate",
        resource_type="model_version",
        user_id=admin.id,
        resource_id=str(activated.id),
        details={"model_name": activated.model_name, "version": activated.version},
    )
    return ModelVersionResponse.model_validate(activated)
