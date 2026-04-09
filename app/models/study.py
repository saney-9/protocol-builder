"""Pydantic models for clinical study input data — aligned with USDM."""

from datetime import date
from enum import Enum
from typing import Optional
from uuid import uuid4

from pydantic import BaseModel, Field


# ── Enumerations ──────────────────────────────────────────────────────────────


class StudyPhase(str, Enum):
    PHASE_1 = "Phase I"
    PHASE_1_2 = "Phase I/II"
    PHASE_2 = "Phase II"
    PHASE_2_3 = "Phase II/III"
    PHASE_3 = "Phase III"
    PHASE_3B = "Phase IIIb"
    PHASE_4 = "Phase IV"


class StudyType(str, Enum):
    INTERVENTIONAL = "Interventional"
    EXPANDED_ACCESS = "Expanded Access"


class RandomizationType(str, Enum):
    NONE = "None"
    SIMPLE = "Simple"
    BLOCK = "Block"
    STRATIFIED = "Stratified"
    ADAPTIVE = "Adaptive"


class BlindingType(str, Enum):
    OPEN_LABEL = "Open-label"
    SINGLE_BLIND = "Single-blind"
    DOUBLE_BLIND = "Double-blind"
    TRIPLE_BLIND = "Triple-blind"


class AllocationRatio(str, Enum):
    ONE_TO_ONE = "1:1"
    TWO_TO_ONE = "2:1"
    THREE_TO_ONE = "3:1"
    OTHER = "Other"


class ObjectiveType(str, Enum):
    PRIMARY = "Primary"
    SECONDARY = "Secondary"
    EXPLORATORY = "Exploratory"


class EndpointType(str, Enum):
    PRIMARY = "Primary"
    SECONDARY = "Secondary"
    EXPLORATORY = "Exploratory"
    SAFETY = "Safety"


class CriterionType(str, Enum):
    INCLUSION = "Inclusion"
    EXCLUSION = "Exclusion"


class InterventionType(str, Enum):
    DRUG = "Drug"
    BIOLOGIC = "Biologic"
    DEVICE = "Device"
    PROCEDURE = "Procedure"
    DIETARY_SUPPLEMENT = "Dietary Supplement"
    OTHER = "Other"


class RouteOfAdministration(str, Enum):
    ORAL = "Oral"
    INTRAVENOUS = "Intravenous"
    SUBCUTANEOUS = "Subcutaneous"
    INTRAMUSCULAR = "Intramuscular"
    TOPICAL = "Topical"
    INHALATION = "Inhalation"
    INTRATHECAL = "Intrathecal"
    OTHER = "Other"


class DurationUnit(str, Enum):
    DAYS = "Days"
    WEEKS = "Weeks"
    MONTHS = "Months"
    YEARS = "Years"


class ArmType(str, Enum):
    EXPERIMENTAL = "Experimental"
    ACTIVE_COMPARATOR = "Active Comparator"
    PLACEBO_COMPARATOR = "Placebo Comparator"
    SHAM_COMPARATOR = "Sham Comparator"
    NO_INTERVENTION = "No Intervention"


class EpochType(str, Enum):
    SCREENING = "Screening"
    RUN_IN = "Run-in"
    TREATMENT = "Treatment"
    FOLLOW_UP = "Follow-up"
    WASHOUT = "Washout"


class ActivityType(str, Enum):
    PROCEDURE = "Procedure"
    ASSESSMENT = "Assessment"
    DATA_COLLECTION = "Data Collection"
    LABORATORY = "Laboratory"
    IMAGING = "Imaging"
    QUESTIONNAIRE = "Questionnaire"
    PHYSICAL_EXAM = "Physical Examination"
    VITAL_SIGNS = "Vital Signs"
    ECG = "ECG"
    INFORMED_CONSENT = "Informed Consent"
    RANDOMIZATION = "Randomization"
    DRUG_ADMINISTRATION = "Drug Administration"


# ── Input Sub-Models ──────────────────────────────────────────────────────────


class StudyIdentification(BaseModel):
    title: str = Field(..., min_length=10, description="Full title of the clinical study")
    short_title: Optional[str] = Field(None, description="Short or abbreviated title")
    protocol_id: str = Field(..., min_length=3, description="Unique protocol identifier")
    version: str = Field(default="1.0", description="Protocol version number")
    version_date: date = Field(default_factory=date.today, description="Version date")
    sponsor: str = Field(..., min_length=2, description="Sponsoring organization")
    phase: StudyPhase
    study_type: StudyType = StudyType.INTERVENTIONAL
    therapeutic_area: str = Field(..., description="Therapeutic area (e.g., Oncology)")
    indication: str = Field(..., description="Target disease or condition")


class ScientificRationale(BaseModel):
    disease_background: str = Field(
        ..., min_length=50,
        description="Background on the disease or condition being studied",
    )
    current_treatment: Optional[str] = Field(None, description="Current standard of care")
    unmet_need: Optional[str] = Field(None, description="Unmet medical need this study addresses")
    mechanism_of_action: str = Field(
        ..., min_length=20,
        description="Mechanism of action of the study intervention",
    )
    prior_studies_summary: Optional[str] = Field(
        None, description="Summary of relevant prior clinical and nonclinical studies",
    )
    study_rationale: str = Field(
        ..., min_length=50,
        description="Rationale for conducting this study",
    )


class ObjectiveInput(BaseModel):
    type: ObjectiveType
    description: str = Field(..., min_length=10, description="Objective description")


class EndpointInput(BaseModel):
    type: EndpointType
    description: str = Field(..., min_length=10, description="Endpoint description")
    measurement: Optional[str] = Field(None, description="How the endpoint will be measured")
    timepoint: Optional[str] = Field(None, description="When the endpoint will be assessed")


class ObjectivesAndEndpoints(BaseModel):
    objectives: list[ObjectiveInput] = Field(..., min_length=1)
    endpoints: list[EndpointInput] = Field(..., min_length=1)


class StudyArmInput(BaseModel):
    name: str = Field(..., min_length=2, description="Arm name")
    type: ArmType
    description: str = Field(..., min_length=5, description="Arm description")
    size: Optional[int] = Field(None, ge=1, description="Planned number of subjects in this arm")


class ActivityInput(BaseModel):
    name: str = Field(..., min_length=2, description="Activity name")
    type: ActivityType
    description: Optional[str] = Field(None, description="Brief description")
    is_conditional: bool = Field(default=False, description="Whether this activity is conditional")


class EncounterInput(BaseModel):
    name: str = Field(..., min_length=2, description="Visit/encounter name, e.g. Visit 1")
    description: Optional[str] = Field(None)
    visit_window: Optional[str] = Field(None, description="Allowed visit window, e.g. ±3 days")
    activities: list[ActivityInput] = Field(default_factory=list, description="Activities at this encounter")


class StudyEpochInput(BaseModel):
    name: str = Field(..., min_length=2, description="Epoch name, e.g. Screening")
    type: EpochType
    order: int = Field(..., ge=1, description="Sequence number of this epoch")
    duration: Optional[int] = Field(None, ge=0)
    duration_unit: Optional[DurationUnit] = None
    description: Optional[str] = Field(None, description="Epoch description")
    encounters: list[EncounterInput] = Field(default_factory=list, description="Encounters in this epoch")


class StudyCellInput(BaseModel):
    arm_name: str = Field(..., description="Name of the study arm")
    epoch_name: str = Field(..., description="Name of the study epoch")
    description: Optional[str] = Field(None, description="What happens in this cell")


class StudyDesignInput(BaseModel):
    randomization: RandomizationType = RandomizationType.NONE
    blinding: BlindingType = BlindingType.OPEN_LABEL
    allocation_ratio: Optional[AllocationRatio] = None
    number_of_arms: int = Field(default=2, ge=1, le=10)
    arms: list[StudyArmInput] = Field(default_factory=list)
    epochs: list[StudyEpochInput] = Field(default_factory=list, description="USDM Study Epochs")
    study_cells: list[StudyCellInput] = Field(default_factory=list, description="USDM Study Cells (Arm × Epoch)")
    study_duration: int = Field(..., ge=1, description="Total study duration value")
    duration_unit: DurationUnit = DurationUnit.WEEKS
    treatment_duration: Optional[int] = Field(None, ge=1)
    treatment_duration_unit: Optional[DurationUnit] = None
    follow_up_duration: Optional[int] = Field(None, ge=0)
    follow_up_duration_unit: Optional[DurationUnit] = None
    adaptive_design: bool = False
    adaptive_design_details: Optional[str] = None


class EligibilityCriterionInput(BaseModel):
    type: CriterionType
    description: str = Field(..., min_length=5, description="Criterion text")
    category: Optional[str] = Field(None, description="Category (e.g., Age, Disease, Laboratory)")


class PopulationInput(BaseModel):
    target_population_description: str = Field(
        ..., min_length=10, description="Description of the target population",
    )
    min_age: Optional[int] = Field(None, ge=0, le=120)
    max_age: Optional[int] = Field(None, ge=0, le=120)
    sex: str = Field(default="All", description="Eligible sex: All, Male, or Female")
    target_sample_size: int = Field(..., ge=1, description="Planned total sample size")
    criteria: list[EligibilityCriterionInput] = Field(..., min_length=1)


class InterventionInput(BaseModel):
    name: str = Field(..., min_length=2, description="Intervention name")
    type: InterventionType
    description: Optional[str] = Field(None, description="Brief description")
    dose: Optional[str] = Field(None, description="Dosage (e.g., 100 mg)")
    route: Optional[RouteOfAdministration] = None
    frequency: Optional[str] = Field(None, description="Dosing frequency (e.g., Once daily)")
    duration: Optional[str] = Field(None, description="Duration of treatment")


class StatisticalConsiderations(BaseModel):
    sample_size_justification: str = Field(
        ..., min_length=20, description="Justification for the planned sample size",
    )
    primary_analysis_method: str = Field(
        ..., min_length=10, description="Primary statistical analysis method",
    )
    significance_level: float = Field(default=0.05, gt=0, lt=1)
    power: float = Field(default=0.80, gt=0, le=1)
    interim_analysis: bool = False
    interim_analysis_details: Optional[str] = None
    missing_data_handling: Optional[str] = None


class SafetyMonitoring(BaseModel):
    adverse_event_reporting: str = Field(
        default="Standard adverse event reporting per ICH E6(R2) guidelines.",
    )
    serious_adverse_event_process: Optional[str] = None
    data_safety_monitoring_board: bool = False
    dsmb_details: Optional[str] = None
    stopping_rules: Optional[str] = None


# ── Complete Study Input ──────────────────────────────────────────────────────


class StudyInput(BaseModel):
    identification: StudyIdentification
    rationale: ScientificRationale
    objectives_and_endpoints: ObjectivesAndEndpoints
    design: StudyDesignInput
    population: PopulationInput
    interventions: list[InterventionInput] = Field(..., min_length=1)
    statistical_considerations: StatisticalConsiderations
    safety: SafetyMonitoring


# ── Response Models ───────────────────────────────────────────────────────────


class StudySummary(BaseModel):
    id: str
    title: str
    protocol_id: str
    phase: str
    sponsor: str
    status: str
    created_at: str


class StudyDetail(BaseModel):
    id: str
    study_input: StudyInput
    status: str
    created_at: str
