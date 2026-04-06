"""Tests for the SPIRIT validation engine."""

import pytest
from app.services.validation_engine import ValidationEngine
from app.models.validation import ValidationStatus


class TestValidationEngine:
    def setup_method(self):
        self.engine = ValidationEngine()

    def test_validate_complete_input(self, sample_study_input):
        report = self.engine.validate(sample_study_input)
        assert report.total_items > 0
        assert report.score > 0

    def test_all_required_pass_for_complete_input(self, sample_study_input):
        report = self.engine.validate(sample_study_input)
        failed_required = [
            item for item in report.items
            if item.status == ValidationStatus.FAIL
        ]
        # A complete input should have no required failures
        assert len(failed_required) == 0, f"Failed items: {[f'{i.item_number}: {i.description}' for i in failed_required]}"

    def test_score_is_100_for_complete_input(self, sample_study_input):
        report = self.engine.validate(sample_study_input)
        assert report.score == 100.0

    def test_report_has_items(self, sample_study_input):
        report = self.engine.validate(sample_study_input)
        assert len(report.items) > 20  # SPIRIT checklist has 30+ items

    def test_categories_covered(self, sample_study_input):
        report = self.engine.validate(sample_study_input)
        categories = {item.category for item in report.items}
        assert "Administrative Information" in categories
        assert "Introduction" in categories

    def test_is_complete_true(self, sample_study_input):
        report = self.engine.validate(sample_study_input)
        assert report.is_complete is True

    def test_validation_item_structure(self, sample_study_input):
        report = self.engine.validate(sample_study_input)
        for item in report.items:
            assert item.item_number
            assert item.category
            assert item.description
            assert item.status in [
                ValidationStatus.PASS,
                ValidationStatus.FAIL,
                ValidationStatus.WARNING,
                ValidationStatus.NOT_APPLICABLE,
            ]
