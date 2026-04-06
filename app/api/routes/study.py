"""Study API routes — CRUD operations for clinical studies."""

from fastapi import APIRouter, HTTPException, status

from app.core.exceptions import StudyNotFoundError
from app.models.study import StudyInput, StudySummary
from app.services.study_service import StudyService
from app.services.validation_engine import ValidationEngine
from app.models.validation import ValidationReport

router = APIRouter(prefix="/studies", tags=["Studies"])

study_service = StudyService()
validation_engine = ValidationEngine()


@router.post("/", response_model=dict, status_code=status.HTTP_201_CREATED)
def create_study(study_input: StudyInput):
    """Create a new study and store it in the graph database."""
    study_id = study_service.create_study(study_input)
    return {"study_id": study_id, "message": "Study created successfully"}


@router.get("/", response_model=list[StudySummary])
def list_studies():
    """List all studies."""
    return study_service.list_studies()


@router.get("/{study_id}")
def get_study(study_id: str):
    """Retrieve full study data by ID."""
    try:
        return study_service.get_study(study_id)
    except StudyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Study {study_id} not found",
        )


@router.delete("/{study_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study(study_id: str):
    """Delete a study and all its connected data."""
    deleted = study_service.delete_study(study_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Study {study_id} not found",
        )


@router.post("/validate", response_model=ValidationReport)
def validate_study(study_input: StudyInput):
    """Validate study input against SPIRIT checklist without saving."""
    return validation_engine.validate(study_input)
