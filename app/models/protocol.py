"""Pydantic models for protocol output and sections."""

from pydantic import BaseModel, Field


class ProtocolSection(BaseModel):
    number: str = Field(..., description="Section number (e.g., '1', '7.1')")
    title: str = Field(..., description="Section title")
    content: str = Field(..., description="Generated section content")
    subsections: list["ProtocolSection"] = Field(default_factory=list)


class ProtocolDocument(BaseModel):
    study_id: str
    protocol_id: str
    title: str
    version: str
    sections: list[ProtocolSection]

    def to_flat_sections(self) -> list[ProtocolSection]:
        """Flatten nested sections into a single list for rendering."""
        flat: list[ProtocolSection] = []
        for section in self.sections:
            flat.append(section)
            for sub in section.subsections:
                flat.append(sub)
        return flat
