"""Template engine — maps structured study data to ICH M11 section structure."""

from app.templates.ich_m11 import ICH_M11_SECTIONS, SectionDefinition


class TemplateEngine:
    """Provides ICH M11 section definitions and ordering."""

    def __init__(self):
        self._sections = ICH_M11_SECTIONS

    def get_sections(self) -> list[SectionDefinition]:
        return list(self._sections)

    def get_required_sections(self) -> list[SectionDefinition]:
        return [s for s in self._sections if s.required]

    def get_section_keys(self) -> list[str]:
        return [s.key for s in self._sections]
