"""Protocol API routes — generation and export."""

from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.core.exceptions import StudyNotFoundError
from app.models.protocol import ProtocolDocument
from app.services.study_service import StudyService
from app.services.protocol_generator import ProtocolGenerator
from app.services.document_export import DocumentExporter
from app.services.validation_engine import ValidationEngine
from app.models.study import StudyInput

router = APIRouter(prefix="/protocol", tags=["Protocol"])

study_service = StudyService()
protocol_generator = ProtocolGenerator()
document_exporter = DocumentExporter()
validation_engine = ValidationEngine()


@router.post("/generate/{study_id}", response_model=ProtocolDocument)
def generate_protocol(study_id: str):
    """Generate a protocol document from a saved study."""
    try:
        study_data = study_service.get_study(study_id)
    except StudyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Study {study_id} not found",
        )
    return protocol_generator.generate(study_data)


@router.post("/generate-from-input", response_model=ProtocolDocument)
def generate_protocol_from_input(study_input: StudyInput):
    """Generate a protocol directly from input data (without saving to DB)."""
    study_data = _input_to_dict(study_input)
    return protocol_generator.generate(study_data)


@router.post("/export/{study_id}")
def export_protocol(study_id: str):
    """Generate and export a protocol as a Word document."""
    try:
        study_data = study_service.get_study(study_id)
    except StudyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Study {study_id} not found",
        )

    protocol = protocol_generator.generate(study_data)
    file_path = document_exporter.export(protocol)

    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@router.post("/export-from-input")
def export_protocol_from_input(study_input: StudyInput):
    """Generate and export a protocol directly from input data as Word document."""
    study_data = _input_to_dict(study_input)
    protocol = protocol_generator.generate(study_data)
    file_path = document_exporter.export(protocol)

    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


def _input_to_dict(si: StudyInput) -> dict:
    """Convert a StudyInput to the flat dict format expected by ProtocolGenerator."""
    ident = si.identification
    rat = si.rationale
    des = si.design

    return {
        "id": "",
        "title": ident.title,
        "short_title": ident.short_title or ident.title,
        "protocol_id": ident.protocol_id,
        "version": ident.version,
        "version_date": str(ident.version_date),
        "sponsor": ident.sponsor,
        "phase": ident.phase.value,
        "study_type": ident.study_type.value,
        "therapeutic_area": ident.therapeutic_area,
        "indication": ident.indication,
        "status": "Draft",
        "rationale": {
            "disease_background": rat.disease_background,
            "current_treatment": rat.current_treatment or "",
            "unmet_need": rat.unmet_need or "",
            "mechanism_of_action": rat.mechanism_of_action,
            "prior_studies_summary": rat.prior_studies_summary or "",
            "study_rationale": rat.study_rationale,
        },
        "design": {
            "randomization": des.randomization.value,
            "blinding": des.blinding.value,
            "allocation_ratio": des.allocation_ratio.value if des.allocation_ratio else "",
            "number_of_arms": des.number_of_arms,
            "study_duration": des.study_duration,
            "duration_unit": des.duration_unit.value,
            "treatment_duration": des.treatment_duration or 0,
            "treatment_duration_unit": des.treatment_duration_unit.value if des.treatment_duration_unit else "",
            "follow_up_duration": des.follow_up_duration or 0,
            "follow_up_duration_unit": des.follow_up_duration_unit.value if des.follow_up_duration_unit else "",
            "adaptive_design": des.adaptive_design,
            "adaptive_design_details": des.adaptive_design_details or "",
        },
        "arms": [
            {
                "name": arm.name,
                "type": arm.type.value,
                "description": arm.description,
                "size": arm.size or 0,
            }
            for arm in des.arms
        ],
        "objectives": [
            {"type": obj.type.value, "description": obj.description}
            for obj in si.objectives_and_endpoints.objectives
        ],
        "endpoints": [
            {
                "type": ep.type.value,
                "description": ep.description,
                "measurement": ep.measurement or "",
                "timepoint": ep.timepoint or "",
            }
            for ep in si.objectives_and_endpoints.endpoints
        ],
        "population": {
            "target_population_description": si.population.target_population_description,
            "min_age": si.population.min_age or 0,
            "max_age": si.population.max_age or 120,
            "sex": si.population.sex,
            "target_sample_size": si.population.target_sample_size,
        },
        "criteria": [
            {
                "type": c.type.value,
                "description": c.description,
                "category": c.category or "",
            }
            for c in si.population.criteria
        ],
        "interventions": [
            {
                "name": intv.name,
                "type": intv.type.value,
                "description": intv.description or "",
                "dose": intv.dose or "",
                "route": intv.route.value if intv.route else "",
                "frequency": intv.frequency or "",
                "duration": intv.duration or "",
            }
            for intv in si.interventions
        ],
        "statistical_plan": {
            "sample_size_justification": si.statistical_considerations.sample_size_justification,
            "primary_analysis_method": si.statistical_considerations.primary_analysis_method,
            "significance_level": si.statistical_considerations.significance_level,
            "power": si.statistical_considerations.power,
            "interim_analysis": si.statistical_considerations.interim_analysis,
            "interim_analysis_details": si.statistical_considerations.interim_analysis_details or "",
            "missing_data_handling": si.statistical_considerations.missing_data_handling or "",
        },
        "safety_plan": {
            "adverse_event_reporting": si.safety.adverse_event_reporting,
            "serious_adverse_event_process": si.safety.serious_adverse_event_process or "",
            "data_safety_monitoring_board": si.safety.data_safety_monitoring_board,
            "dsmb_details": si.safety.dsmb_details or "",
            "stopping_rules": si.safety.stopping_rules or "",
        },
    }
