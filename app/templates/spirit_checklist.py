"""SPIRIT 2013 checklist definitions for protocol completeness validation.

Based on the SPIRIT (Standard Protocol Items: Recommendations for
Interventional Trials) 2013 statement, adapted for automated validation
against structured study input data.
"""

from dataclasses import dataclass
from enum import Enum


class SPIRITCategory(str, Enum):
    ADMINISTRATIVE = "Administrative Information"
    INTRODUCTION = "Introduction"
    METHODS_PARTICIPANTS = "Methods: Participants, Interventions, Outcomes"
    METHODS_ASSIGNMENT = "Methods: Assignment of Interventions"
    METHODS_DATA = "Methods: Data Collection, Management, and Analysis"
    ETHICS = "Ethics and Dissemination"


@dataclass
class SPIRITItem:
    item_number: str
    category: SPIRITCategory
    description: str
    data_field: str  # dot-path to the StudyInput field to check
    required: bool = True


# SPIRIT 2013 checklist items mapped to StudyInput fields
SPIRIT_CHECKLIST: list[SPIRITItem] = [
    # ── Administrative Information ────────────────────────────────────────
    SPIRITItem(
        item_number="1",
        category=SPIRITCategory.ADMINISTRATIVE,
        description="Descriptive title identifying the study design, population, interventions, and primary outcome",
        data_field="identification.title",
    ),
    SPIRITItem(
        item_number="2a",
        category=SPIRITCategory.ADMINISTRATIVE,
        description="Trial identifier (protocol ID)",
        data_field="identification.protocol_id",
    ),
    SPIRITItem(
        item_number="2b",
        category=SPIRITCategory.ADMINISTRATIVE,
        description="Registry identifier(s) for the trial",
        data_field="identification.protocol_id",
        required=False,
    ),
    SPIRITItem(
        item_number="3",
        category=SPIRITCategory.ADMINISTRATIVE,
        description="Protocol version date and version number",
        data_field="identification.version",
    ),
    SPIRITItem(
        item_number="4",
        category=SPIRITCategory.ADMINISTRATIVE,
        description="Funding source(s) and sponsor",
        data_field="identification.sponsor",
    ),
    SPIRITItem(
        item_number="5a",
        category=SPIRITCategory.ADMINISTRATIVE,
        description="Name and contact of the sponsor",
        data_field="identification.sponsor",
    ),
    SPIRITItem(
        item_number="5b",
        category=SPIRITCategory.ADMINISTRATIVE,
        description="Role of sponsor and funders",
        data_field="identification.sponsor",
        required=False,
    ),
    SPIRITItem(
        item_number="5c",
        category=SPIRITCategory.ADMINISTRATIVE,
        description="Name and contact of principal investigators",
        data_field="identification.sponsor",
        required=False,
    ),

    # ── Introduction ──────────────────────────────────────────────────────
    SPIRITItem(
        item_number="6a",
        category=SPIRITCategory.INTRODUCTION,
        description="Background — description of the health condition and existing knowledge",
        data_field="rationale.disease_background",
    ),
    SPIRITItem(
        item_number="6b",
        category=SPIRITCategory.INTRODUCTION,
        description="Background — explanation for the choice of comparators",
        data_field="rationale.current_treatment",
        required=False,
    ),
    SPIRITItem(
        item_number="7",
        category=SPIRITCategory.INTRODUCTION,
        description="Study rationale — why the study is needed",
        data_field="rationale.study_rationale",
    ),
    SPIRITItem(
        item_number="8",
        category=SPIRITCategory.INTRODUCTION,
        description="Specific objectives or hypotheses",
        data_field="objectives_and_endpoints.objectives",
    ),

    # ── Methods: Participants, Interventions, Outcomes ────────────────────
    SPIRITItem(
        item_number="9",
        category=SPIRITCategory.METHODS_PARTICIPANTS,
        description="Study design description (type, framework, allocation ratio)",
        data_field="design.randomization",
    ),
    SPIRITItem(
        item_number="10",
        category=SPIRITCategory.METHODS_PARTICIPANTS,
        description="Study setting — description of study sites",
        data_field="identification.therapeutic_area",
        required=False,
    ),
    SPIRITItem(
        item_number="11",
        category=SPIRITCategory.METHODS_PARTICIPANTS,
        description="Eligibility criteria for participants",
        data_field="population.criteria",
    ),
    SPIRITItem(
        item_number="12",
        category=SPIRITCategory.METHODS_PARTICIPANTS,
        description="Interventions — description with sufficient detail for replication",
        data_field="interventions",
    ),
    SPIRITItem(
        item_number="13",
        category=SPIRITCategory.METHODS_PARTICIPANTS,
        description="Primary, secondary, and other outcomes with time points of measurement",
        data_field="objectives_and_endpoints.endpoints",
    ),
    SPIRITItem(
        item_number="14",
        category=SPIRITCategory.METHODS_PARTICIPANTS,
        description="Sample size — number of participants needed and how determined",
        data_field="population.target_sample_size",
    ),

    # ── Methods: Assignment of Interventions ──────────────────────────────
    SPIRITItem(
        item_number="15",
        category=SPIRITCategory.METHODS_ASSIGNMENT,
        description="Allocation — method of generating the allocation sequence",
        data_field="design.randomization",
        required=False,
    ),
    SPIRITItem(
        item_number="16a",
        category=SPIRITCategory.METHODS_ASSIGNMENT,
        description="Blinding — who will be blinded",
        data_field="design.blinding",
    ),
    SPIRITItem(
        item_number="16b",
        category=SPIRITCategory.METHODS_ASSIGNMENT,
        description="Procedure for unblinding, if applicable",
        data_field="design.blinding",
        required=False,
    ),

    # ── Methods: Data Collection, Management, and Analysis ────────────────
    SPIRITItem(
        item_number="18a",
        category=SPIRITCategory.METHODS_DATA,
        description="Plans for data collection — assessment schedule",
        data_field="design.study_duration",
    ),
    SPIRITItem(
        item_number="20a",
        category=SPIRITCategory.METHODS_DATA,
        description="Statistical methods for primary and secondary outcomes",
        data_field="statistical_considerations.primary_analysis_method",
    ),
    SPIRITItem(
        item_number="20b",
        category=SPIRITCategory.METHODS_DATA,
        description="Methods for additional analyses (subgroup, adjusted analyses)",
        data_field="statistical_considerations.interim_analysis",
        required=False,
    ),
    SPIRITItem(
        item_number="20c",
        category=SPIRITCategory.METHODS_DATA,
        description="Definition of analysis population for each outcome",
        data_field="statistical_considerations.sample_size_justification",
    ),

    # ── Ethics and Dissemination ──────────────────────────────────────────
    SPIRITItem(
        item_number="22",
        category=SPIRITCategory.ETHICS,
        description="Plans for seeking ethics/IRB approval",
        data_field="identification.sponsor",
        required=False,
    ),
    SPIRITItem(
        item_number="24",
        category=SPIRITCategory.ETHICS,
        description="Plans for informed consent",
        data_field="identification.sponsor",
        required=False,
    ),
    SPIRITItem(
        item_number="30",
        category=SPIRITCategory.ETHICS,
        description="Adverse event reporting and harms safety monitoring",
        data_field="safety.adverse_event_reporting",
    ),
    SPIRITItem(
        item_number="31a",
        category=SPIRITCategory.ETHICS,
        description="Plans for interim analysis and stopping guidelines",
        data_field="safety.stopping_rules",
        required=False,
    ),
    SPIRITItem(
        item_number="21a",
        category=SPIRITCategory.ETHICS,
        description="Data Safety Monitoring Board composition and role",
        data_field="safety.data_safety_monitoring_board",
        required=False,
    ),
]


def get_required_items() -> list[SPIRITItem]:
    """Return only required SPIRIT checklist items."""
    return [item for item in SPIRIT_CHECKLIST if item.required]


def get_items_by_category(category: SPIRITCategory) -> list[SPIRITItem]:
    """Return SPIRIT items filtered by category."""
    return [item for item in SPIRIT_CHECKLIST if item.category == category]
