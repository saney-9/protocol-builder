"""AI content generation routes."""

from pydantic import BaseModel
from fastapi import APIRouter

from app.services.ai_service import AIProtocolService

router = APIRouter(prefix="/ai", tags=["AI"])
ai_service = AIProtocolService()


class SectionRequest(BaseModel):
    section_key: str
    study_data: dict


class CriteriaRequest(BaseModel):
    indication: str
    phase: str


@router.post("/generate-section")
def generate_section(req: SectionRequest):
    """Generate AI content for a protocol section."""
    content = ai_service.generate_section(req.section_key, req.study_data)
    return {"section_key": req.section_key, "content": content}


@router.post("/suggest-criteria")
def suggest_criteria(req: CriteriaRequest):
    """Get AI-suggested eligibility criteria."""
    criteria = ai_service.suggest_criteria(req.indication, req.phase)
    return {"criteria": criteria}


@router.post("/generate-synopsis")
def generate_synopsis(req: dict):
    """Generate an AI-powered study synopsis."""
    synopsis = ai_service.generate_synopsis(req)
    return {"synopsis": synopsis}
