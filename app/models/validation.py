"""Pydantic models for SPIRIT-based validation results."""

from enum import Enum
from pydantic import BaseModel, Field


class ValidationStatus(str, Enum):
    PASS = "Pass"
    FAIL = "Fail"
    WARNING = "Warning"
    NOT_APPLICABLE = "N/A"


class ValidationItem(BaseModel):
    item_number: str
    category: str
    description: str
    status: ValidationStatus
    message: str = ""


class ValidationReport(BaseModel):
    study_id: str
    total_items: int
    passed: int
    failed: int
    warnings: int
    score: float = Field(description="Compliance score as percentage 0-100")
    items: list[ValidationItem]

    @property
    def is_complete(self) -> bool:
        return self.failed == 0
