"""Protocol API routes — generation and export."""

from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, Response
from loguru import logger

from app.api.routes.auth import get_current_user
from app.core.exceptions import StudyNotFoundError
from app.models.protocol import ProtocolDocument
from app.services.study_service import StudyService
from app.services.protocol_generator import ProtocolGenerator
from app.services.document_export import DocumentExporter
from app.services.pdf_export import PDFExporter
from app.services.validation_engine import ValidationEngine
from app.models.study import StudyInput

router = APIRouter(prefix="/protocol", tags=["Protocol"])

study_service = StudyService()
protocol_generator = ProtocolGenerator()
document_exporter = DocumentExporter()
pdf_exporter = PDFExporter()
validation_engine = ValidationEngine()


@router.post("/generate/{study_id}", response_model=ProtocolDocument)
def generate_protocol(study_id: str, user: dict = Depends(get_current_user)):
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
def generate_protocol_from_input(study_input: StudyInput, user: dict = Depends(get_current_user)):
    """Generate a protocol from input data and save to database."""
    _save_to_db(study_input)
    study_data = _input_to_dict(study_input)
    return protocol_generator.generate(study_data)


@router.post("/export/{study_id}")
def export_protocol(study_id: str, user: dict = Depends(get_current_user)):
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
def export_protocol_from_input(study_input: StudyInput, user: dict = Depends(get_current_user)):
    """Generate and export a protocol as Word document and save to database."""
    _save_to_db(study_input)
    study_data = _input_to_dict(study_input)
    protocol = protocol_generator.generate(study_data)
    file_path = document_exporter.export(protocol)

    return FileResponse(
        path=str(file_path),
        filename=file_path.name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@router.post("/pdf-from-input")
def pdf_protocol_from_input(study_input: StudyInput, user: dict = Depends(get_current_user)):
    """Generate and export a protocol as PDF and save to database."""
    _save_to_db(study_input)
    study_data = _input_to_dict(study_input)
    protocol = protocol_generator.generate(study_data)
    pdf_bytes = pdf_exporter.export_bytes(protocol)
    filename = f"{protocol.protocol_id}_v{protocol.version}.pdf"

    return Response(
        content=bytes(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.get("/usdm-export/{study_id}")
def usdm_export(study_id: str, user: dict = Depends(get_current_user)):
    """Export study as USDM-compliant JSON."""
    try:
        study_data = study_service.get_study(study_id)
    except StudyNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Study {study_id} not found",
        )
    usdm = {
        "usdm_version": "3.0",
        "export_date": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "study": {
            "id": study_data.get("id"),
            "title": study_data.get("title"),
            "protocol_id": study_data.get("protocol_id"),
            "phase": study_data.get("phase"),
            "study_type": study_data.get("study_type"),
            "sponsor": study_data.get("sponsor"),
            "indication": study_data.get("indication"),
            "therapeutic_area": study_data.get("therapeutic_area"),
            "protocol_version": study_data.get("protocol_version", {}),
            "study_design": {
                **study_data.get("design", {}),
                "arms": study_data.get("arms", []),
                "epochs": study_data.get("epochs", []),
                "study_cells": study_data.get("study_cells", []),
            },
            "objectives": study_data.get("objectives", []),
            "endpoints": study_data.get("endpoints", []),
            "population": {
                **study_data.get("population", {}),
                "eligibility_criteria": study_data.get("criteria", []),
            },
            "interventions": study_data.get("interventions", []),
            "statistical_plan": study_data.get("statistical_plan", {}),
            "safety_plan": study_data.get("safety_plan", {}),
        },
    }
    return usdm


@router.post("/usdm-export-from-input")
def usdm_export_from_input(study_input: StudyInput, user: dict = Depends(get_current_user)):
    """Export input data as USDM-compliant JSON (without needing a saved study)."""
    study_data = _input_to_dict(study_input)
    usdm = {
        "usdm_version": "3.0",
        "export_date": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(),
        "study": study_data,
    }
    return usdm


def _save_to_db(study_input: StudyInput) -> None:
    """Persist study data to Neo4j. Logs errors but does not block the request."""
    try:
        study_id = study_service.create_study(study_input)
        logger.info(f"Study saved to Neo4j: {study_id}")
    except Exception as exc:
        logger.warning(f"Could not save study to Neo4j (non-blocking): {exc}")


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
        "epochs": [
            {
                "name": ep.name,
                "type": ep.type.value,
                "sequence_order": ep.order,
                "duration": ep.duration or 0,
                "duration_unit": ep.duration_unit.value if ep.duration_unit else "",
                "description": ep.description or "",
                "encounters": [
                    {
                        "name": enc.name,
                        "description": enc.description or "",
                        "visit_window": enc.visit_window or "",
                        "activities": [
                            {
                                "name": act.name,
                                "type": act.type.value,
                                "description": act.description or "",
                                "is_conditional": act.is_conditional,
                            }
                            for act in enc.activities
                        ],
                    }
                    for enc in ep.encounters
                ],
            }
            for ep in des.epochs
        ],
        "study_cells": [
            {
                "arm_name": cell.arm_name,
                "epoch_name": cell.epoch_name,
                "description": cell.description or "",
            }
            for cell in des.study_cells
        ],
    }
