"""Custom exceptions for the application."""


class ProtocolGeneratorError(Exception):
    """Base exception for protocol generator."""


class StudyNotFoundError(ProtocolGeneratorError):
    """Raised when a study is not found in the database."""

    def __init__(self, study_id: str):
        self.study_id = study_id
        super().__init__(f"Study not found: {study_id}")


class DatabaseConnectionError(ProtocolGeneratorError):
    """Raised when database connection fails."""


class ValidationError(ProtocolGeneratorError):
    """Raised when protocol validation fails."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__(f"Validation failed with {len(errors)} error(s)")


class DocumentExportError(ProtocolGeneratorError):
    """Raised when document export fails."""


class IncompleteStudyError(ProtocolGeneratorError):
    """Raised when study data is incomplete for protocol generation."""

    def __init__(self, missing_sections: list[str]):
        self.missing_sections = missing_sections
        super().__init__(f"Incomplete study data. Missing: {', '.join(missing_sections)}")
