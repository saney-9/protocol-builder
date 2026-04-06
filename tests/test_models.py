"""Tests for Pydantic data models."""

import pytest
from datetime import date
from pydantic import ValidationError

from app.models.study import (
    StudyIdentification,
    StudyPhase,
    ObjectiveInput,
    ObjectiveType,
    StudyInput,
)
from app.models.protocol import ProtocolDocument, ProtocolSection
from app.models.validation import ValidationReport, ValidationItem, ValidationStatus


class TestStudyIdentification:
    def test_valid_identification(self):
        ident = StudyIdentification(
            title="A Phase III Study of Drug X in NSCLC Patients",
            protocol_id="SPONSOR-001",
            sponsor="PharmaCorp",
            phase=StudyPhase.PHASE_3,
            therapeutic_area="Oncology",
            indication="NSCLC",
        )
        assert ident.title == "A Phase III Study of Drug X in NSCLC Patients"
        assert ident.protocol_id == "SPONSOR-001"
        assert ident.version == "1.0"

    def test_title_too_short(self):
        with pytest.raises(ValidationError):
            StudyIdentification(
                title="Short",
                protocol_id="SPONSOR-001",
                sponsor="PharmaCorp",
                phase=StudyPhase.PHASE_3,
                therapeutic_area="Oncology",
                indication="NSCLC",
            )

    def test_protocol_id_too_short(self):
        with pytest.raises(ValidationError):
            StudyIdentification(
                title="A Phase III Study of Drug X in NSCLC Patients",
                protocol_id="SP",
                sponsor="PharmaCorp",
                phase=StudyPhase.PHASE_3,
                therapeutic_area="Oncology",
                indication="NSCLC",
            )


class TestObjectiveInput:
    def test_valid_objective(self):
        obj = ObjectiveInput(type=ObjectiveType.PRIMARY, description="Evaluate PFS in patients")
        assert obj.type == ObjectiveType.PRIMARY

    def test_description_too_short(self):
        with pytest.raises(ValidationError):
            ObjectiveInput(type=ObjectiveType.PRIMARY, description="Short")


class TestStudyInput:
    def test_complete_study_input(self, sample_study_input):
        assert sample_study_input.identification.protocol_id == "SPONSOR-DRUGX-301"
        assert len(sample_study_input.objectives_and_endpoints.objectives) == 4
        assert len(sample_study_input.population.criteria) == 9
        assert len(sample_study_input.interventions) == 2


class TestProtocolDocument:
    def test_flat_sections(self):
        doc = ProtocolDocument(
            study_id="test",
            protocol_id="TEST-001",
            title="Test Protocol",
            version="1.0",
            sections=[
                ProtocolSection(
                    number="1",
                    title="Section 1",
                    content="Content",
                    subsections=[
                        ProtocolSection(number="1.1", title="Sub 1.1", content="Sub content"),
                    ],
                ),
            ],
        )
        flat = doc.to_flat_sections()
        assert len(flat) == 2
        assert flat[0].number == "1"
        assert flat[1].number == "1.1"


class TestValidationReport:
    def test_is_complete(self):
        report = ValidationReport(
            study_id="test",
            total_items=5,
            passed=5,
            failed=0,
            warnings=0,
            score=100.0,
            items=[],
        )
        assert report.is_complete is True

    def test_is_not_complete(self):
        report = ValidationReport(
            study_id="test",
            total_items=5,
            passed=4,
            failed=1,
            warnings=0,
            score=80.0,
            items=[],
        )
        assert report.is_complete is False
