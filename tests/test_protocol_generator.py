"""Tests for the protocol generation engine."""

import pytest
from app.services.protocol_generator import ProtocolGenerator
from app.models.protocol import ProtocolDocument


class TestProtocolGenerator:
    def setup_method(self):
        self.generator = ProtocolGenerator()

    def test_generate_produces_document(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        assert isinstance(result, ProtocolDocument)
        assert result.protocol_id == "SPONSOR-DRUGX-301"

    def test_all_ich_m11_sections_generated(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        # ICH M11 has 19 top-level sections
        assert len(result.sections) == 19

    def test_section_numbers_sequential(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        numbers = [s.number for s in result.sections]
        expected = [str(i) for i in range(1, 20)]
        assert numbers == expected

    def test_title_page_content(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        title_section = result.sections[0]
        assert "SPONSOR-DRUGX-301" in title_section.content
        assert "PharmaCorp" in title_section.content
        assert "CONFIDENTIAL" in title_section.content

    def test_synopsis_content(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        synopsis = result.sections[1]
        assert "Phase III" in synopsis.content
        assert "NSCLC" in synopsis.content or "Non-Small Cell Lung Cancer" in synopsis.content

    def test_objectives_has_subsections(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        obj_section = result.sections[6]  # Section 7
        assert obj_section.title == "Study Objectives and Endpoints"
        assert len(obj_section.subsections) == 2  # Objectives + Endpoints

    def test_population_criteria(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        pop_section = result.sections[8]  # Section 9
        assert pop_section.title == "Study Population"
        # Should have subsections for target pop, inclusion, exclusion
        assert len(pop_section.subsections) >= 3

    def test_statistical_section(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        stat_section = result.sections[13]  # Section 14
        assert stat_section.title == "Statistical Considerations"
        # Should have sample size, populations, methods, and interim analysis
        assert len(stat_section.subsections) >= 3

    def test_safety_section_dsmb(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        safety_section = result.sections[14]  # Section 15
        assert safety_section.title == "Safety Reporting and Monitoring"
        # Should include DSMB subsection since it's enabled
        dsmb_subs = [s for s in safety_section.subsections if "DSMB" in s.title or "Data Safety" in s.title]
        assert len(dsmb_subs) == 1

    def test_flat_sections_count(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        flat = result.to_flat_sections()
        # Should have more sections than top-level (due to subsections)
        assert len(flat) > 19

    def test_rationale_subsections(self, sample_study_data):
        result = self.generator.generate(sample_study_data)
        rationale = result.sections[5]  # Section 6
        assert rationale.title == "Study Rationale and Background"
        # Should include disease background, current treatment, unmet need, MOA, prior studies, rationale
        assert len(rationale.subsections) >= 5
