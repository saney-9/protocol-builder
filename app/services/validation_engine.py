"""SPIRIT-based validation engine.

Validates study data against the SPIRIT 2013 checklist to ensure
protocol completeness and compliance.
"""

from app.models.study import StudyInput
from app.models.validation import ValidationItem, ValidationReport, ValidationStatus
from app.templates.spirit_checklist import SPIRIT_CHECKLIST, SPIRITItem


class ValidationEngine:
    """Validates a StudyInput against the SPIRIT 2013 checklist."""

    def validate(self, study_input: StudyInput) -> ValidationReport:
        """Run all SPIRIT checklist validations and return a report."""
        items: list[ValidationItem] = []

        for spirit_item in SPIRIT_CHECKLIST:
            result = self._check_item(spirit_item, study_input)
            items.append(result)

        passed = sum(1 for i in items if i.status == ValidationStatus.PASS)
        failed = sum(1 for i in items if i.status == ValidationStatus.FAIL)
        warnings = sum(1 for i in items if i.status == ValidationStatus.WARNING)
        total = len(items)
        scorable = passed + failed  # exclude warnings and N/A from score base
        score = (passed / scorable * 100) if scorable > 0 else 0.0

        return ValidationReport(
            study_id="",
            total_items=total,
            passed=passed,
            failed=failed,
            warnings=warnings,
            score=round(score, 1),
            items=items,
        )

    def _check_item(self, item: SPIRITItem, si: StudyInput) -> ValidationItem:
        """Check a single SPIRIT item against the study input."""
        value = self._resolve_field(item.data_field, si)
        status, message = self._evaluate(value, item)

        return ValidationItem(
            item_number=item.item_number,
            category=item.category.value,
            description=item.description,
            status=status,
            message=message,
        )

    def _resolve_field(self, dot_path: str, si: StudyInput):
        """Resolve a dot-notation field path to its value on StudyInput."""
        parts = dot_path.split(".")
        obj = si
        for part in parts:
            if obj is None:
                return None
            if isinstance(obj, dict):
                obj = obj.get(part)
            elif isinstance(obj, list):
                return obj if obj else None
            elif hasattr(obj, part):
                obj = getattr(obj, part)
            else:
                return None
        return obj

    def _evaluate(self, value, item: SPIRITItem) -> tuple[ValidationStatus, str]:
        """Evaluate whether a field value satisfies the SPIRIT requirement."""
        # List fields — check non-empty
        if isinstance(value, list):
            if len(value) > 0:
                return ValidationStatus.PASS, f"Provided ({len(value)} item(s))"
            if item.required:
                return ValidationStatus.FAIL, "Required but not provided"
            return ValidationStatus.WARNING, "Optional — not provided"

        # Boolean fields
        if isinstance(value, bool):
            return ValidationStatus.PASS, f"Set to {value}"

        # Numeric fields
        if isinstance(value, (int, float)):
            if value > 0:
                return ValidationStatus.PASS, f"Value: {value}"
            if item.required:
                return ValidationStatus.FAIL, "Required value is zero or missing"
            return ValidationStatus.WARNING, "Optional — value is zero"

        # String fields
        if isinstance(value, str):
            if value.strip():
                return ValidationStatus.PASS, "Provided"
            if item.required:
                return ValidationStatus.FAIL, "Required but empty"
            return ValidationStatus.WARNING, "Optional — not provided"

        # Enum fields
        if value is not None and hasattr(value, "value"):
            return ValidationStatus.PASS, f"Value: {value.value}"

        # None
        if value is None:
            if not item.required:
                return ValidationStatus.NOT_APPLICABLE, "Optional — not applicable"
            return ValidationStatus.FAIL, "Required but not provided"

        # Fallback for other types (e.g., date, Pydantic models)
        return ValidationStatus.PASS, "Provided"
