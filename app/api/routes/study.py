"""Study API routes — CRUD operations for clinical studies."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.routes.auth import get_current_user, require_role
from app.core.exceptions import StudyNotFoundError
from app.models.study import StudyInput, StudySummary
from app.services.auth_service import UserRole
from app.services.study_service import StudyService
from app.services.validation_engine import ValidationEngine
from app.models.validation import ValidationReport

router = APIRouter(prefix="/studies", tags=["Studies"])

study_service = StudyService()
validation_engine = ValidationEngine()


@router.post("/", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_study(study_input: StudyInput, user: dict = Depends(get_current_user)):
    """Create a new study and store it in the graph database."""
    study_id = study_service.create_study(study_input, created_by=user.get("email", ""))
    return {"study_id": study_id, "message": "Study created successfully"}


@router.get("/", response_model=list[StudySummary])
def list_studies(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    user: dict = Depends(get_current_user),
):
    """List all studies with pagination."""
    return study_service.list_studies(skip=skip, limit=limit)


@router.get("/{study_id}")
def get_study(study_id: str, user: dict = Depends(get_current_user)):
    """Retrieve full study data by ID."""
    try:
        return study_service.get_study(study_id)
    except StudyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Study {study_id} not found",
        )


@router.put("/{study_id}", response_model=dict)
def update_study(
    study_id: str,
    study_input: StudyInput,
    user: dict = Depends(get_current_user),
):
    """Update an existing study (delete + recreate)."""
    try:
        study_service.get_study(study_id)
    except StudyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Study {study_id} not found",
        )
    study_service.delete_study(study_id)
    new_id = study_service.create_study(study_input, created_by=user.get("email", ""))
    return {"study_id": new_id, "message": "Study updated successfully"}


@router.delete("/{study_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study(
    study_id: str,
    user: dict = Depends(require_role(UserRole.ADMIN, UserRole.MEDICAL_WRITER)),
):
    """Delete a study and all its connected data."""
    deleted = study_service.delete_study(study_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Study {study_id} not found",
        )


@router.post("/validate", response_model=ValidationReport)
def validate_study(study_input: StudyInput, user: dict = Depends(get_current_user)):
    """Validate study input against SPIRIT checklist without saving."""
    return validation_engine.validate(study_input)
