"""ICH M11 protocol section definitions.

Defines the standard section hierarchy for clinical protocol documents
as specified by the ICH M11 guideline for clinical trial protocol structure.
"""

from dataclasses import dataclass


@dataclass
class SectionDefinition:
    number: str
    title: str
    key: str
    required: bool = True
    description: str = ""


# ICH M11 section hierarchy for interventional clinical trials
ICH_M11_SECTIONS: list[SectionDefinition] = [
    SectionDefinition(
        number="1",
        title="Title Page",
        key="title_page",
        description="Protocol title, identifier, version, sponsor, and key identifiers.",
    ),
    SectionDefinition(
        number="2",
        title="Synopsis",
        key="synopsis",
        description="Concise overview of the entire protocol.",
    ),
    SectionDefinition(
        number="3",
        title="Table of Contents",
        key="table_of_contents",
        required=False,
        description="Auto-generated table of contents.",
    ),
    SectionDefinition(
        number="4",
        title="List of Abbreviations and Definitions of Terms",
        key="abbreviations",
        required=False,
        description="Abbreviations and terminology used throughout the protocol.",
    ),
    SectionDefinition(
        number="5",
        title="Introduction",
        key="introduction",
        description="Brief introductory statement for the protocol.",
    ),
    SectionDefinition(
        number="6",
        title="Study Rationale and Background",
        key="rationale_background",
        description="Scientific rationale, disease background, and justification for the study.",
    ),
    SectionDefinition(
        number="7",
        title="Study Objectives and Endpoints",
        key="objectives_endpoints",
        description="Primary, secondary, and exploratory objectives with corresponding endpoints.",
    ),
    SectionDefinition(
        number="8",
        title="Study Design",
        key="study_design",
        description=(
            "Overall design, including randomization, blinding, treatment arms, "
            "study duration, and schema."
        ),
    ),
    SectionDefinition(
        number="9",
        title="Study Population",
        key="study_population",
        description="Target population, inclusion/exclusion criteria, and sample size.",
    ),
    SectionDefinition(
        number="10",
        title="Study Intervention",
        key="study_intervention",
        description="Description of study interventions including dose, route, and regimen.",
    ),
    SectionDefinition(
        number="11",
        title="Concomitant Therapy",
        key="concomitant_therapy",
        description="Permitted and prohibited concomitant medications and therapies.",
    ),
    SectionDefinition(
        number="12",
        title="Discontinuation of Study Intervention and Participant Withdrawal",
        key="discontinuation",
        description="Criteria and procedures for discontinuation and withdrawal.",
    ),
    SectionDefinition(
        number="13",
        title="Study Assessments and Procedures",
        key="assessments_procedures",
        description="Efficacy, safety, and other assessments; schedule of activities.",
    ),
    SectionDefinition(
        number="14",
        title="Statistical Considerations",
        key="statistical_considerations",
        description="Statistical hypotheses, sample size, analysis populations, and methods.",
    ),
    SectionDefinition(
        number="15",
        title="Safety Reporting and Monitoring",
        key="safety_reporting",
        description="Adverse event definitions, reporting, and safety monitoring plan.",
    ),
    SectionDefinition(
        number="16",
        title="Quality Management",
        key="quality_management",
        required=False,
        description="Quality tolerance limits, risk management, and data quality.",
    ),
    SectionDefinition(
        number="17",
        title="Regulatory, Ethical, and Study Oversight",
        key="regulatory_ethics",
        description="Regulatory compliance, ethics committee, informed consent, and oversight.",
    ),
    SectionDefinition(
        number="18",
        title="References",
        key="references",
        required=False,
        description="Literature and regulatory references.",
    ),
    SectionDefinition(
        number="19",
        title="Appendices",
        key="appendices",
        required=False,
        description="Supplementary materials and schedule of activities table.",
    ),
]


def get_section_by_key(key: str) -> SectionDefinition | None:
    """Retrieve a section definition by its key."""
    for section in ICH_M11_SECTIONS:
        if section.key == key:
            return section
    return None


def get_required_sections() -> list[SectionDefinition]:
    """Return only required sections."""
    return [s for s in ICH_M11_SECTIONS if s.required]
