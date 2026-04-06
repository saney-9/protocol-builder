"""Pytest configuration and shared fixtures."""

import pytest
from datetime import date

from app.models.study import (
    StudyInput,
    StudyIdentification,
    ScientificRationale,
    ObjectivesAndEndpoints,
    ObjectiveInput,
    EndpointInput,
    StudyDesignInput,
    PopulationInput,
    EligibilityCriterionInput,
    InterventionInput,
    StatisticalConsiderations,
    SafetyMonitoring,
    StudyPhase,
    StudyType,
    RandomizationType,
    BlindingType,
    ObjectiveType,
    EndpointType,
    CriterionType,
    InterventionType,
    RouteOfAdministration,
    DurationUnit,
    ArmType,
    StudyArmInput,
)


@pytest.fixture
def sample_study_input() -> StudyInput:
    """Provides a complete, valid StudyInput for testing."""
    return StudyInput(
        identification=StudyIdentification(
            title="A Phase III, Randomized, Double-Blind, Placebo-Controlled Study of Drug X in Patients with Advanced Non-Small Cell Lung Cancer",
            short_title="Drug X NSCLC Phase III",
            protocol_id="SPONSOR-DRUGX-301",
            version="1.0",
            version_date=date(2026, 4, 6),
            sponsor="PharmaCorp Inc.",
            phase=StudyPhase.PHASE_3,
            study_type=StudyType.INTERVENTIONAL,
            therapeutic_area="Oncology",
            indication="Advanced Non-Small Cell Lung Cancer (NSCLC)",
        ),
        rationale=ScientificRationale(
            disease_background=(
                "Non-small cell lung cancer (NSCLC) accounts for approximately 85% of all lung cancer cases "
                "and remains the leading cause of cancer-related mortality worldwide. Despite advances in "
                "targeted therapies and immunotherapy, the 5-year survival rate for advanced NSCLC remains below 20%."
            ),
            current_treatment="Current standard of care includes platinum-based chemotherapy, immune checkpoint inhibitors, and targeted therapies for actionable mutations.",
            unmet_need="Patients who progress on first-line therapy have limited effective treatment options.",
            mechanism_of_action=(
                "Drug X is a novel selective inhibitor of the XYZ kinase pathway, which is upregulated in "
                "approximately 40% of NSCLC tumors. By inhibiting XYZ kinase, Drug X blocks downstream "
                "signaling cascades critical for tumor cell proliferation and survival."
            ),
            prior_studies_summary=(
                "In a Phase II study (SPONSOR-DRUGX-201), Drug X demonstrated an objective response rate of "
                "35% in patients with XYZ-positive NSCLC, with a median progression-free survival of 8.2 months."
            ),
            study_rationale=(
                "Based on the promising efficacy and acceptable safety profile observed in Phase II, "
                "this Phase III study is designed to confirm the clinical benefit of Drug X compared to "
                "placebo in patients with advanced NSCLC expressing the XYZ biomarker."
            ),
        ),
        objectives_and_endpoints=ObjectivesAndEndpoints(
            objectives=[
                ObjectiveInput(type=ObjectiveType.PRIMARY, description="To evaluate the efficacy of Drug X compared to placebo as measured by progression-free survival (PFS)"),
                ObjectiveInput(type=ObjectiveType.SECONDARY, description="To assess overall survival (OS) in patients treated with Drug X versus placebo"),
                ObjectiveInput(type=ObjectiveType.SECONDARY, description="To evaluate the objective response rate (ORR) per RECIST v1.1"),
                ObjectiveInput(type=ObjectiveType.EXPLORATORY, description="To explore potential predictive biomarkers for Drug X response"),
            ],
            endpoints=[
                EndpointInput(type=EndpointType.PRIMARY, description="Progression-free survival (PFS)", measurement="RECIST v1.1 by blinded independent central review", timepoint="From randomization to first documented progression or death"),
                EndpointInput(type=EndpointType.SECONDARY, description="Overall survival (OS)", measurement="Time from randomization to death from any cause", timepoint="Throughout the study"),
                EndpointInput(type=EndpointType.SECONDARY, description="Objective response rate (ORR)", measurement="RECIST v1.1", timepoint="Every 8 weeks"),
                EndpointInput(type=EndpointType.SAFETY, description="Incidence and severity of adverse events", measurement="CTCAE v5.0", timepoint="Throughout the study"),
            ],
        ),
        design=StudyDesignInput(
            randomization=RandomizationType.STRATIFIED,
            blinding=BlindingType.DOUBLE_BLIND,
            allocation_ratio=None,
            number_of_arms=2,
            arms=[
                StudyArmInput(name="Drug X", type=ArmType.EXPERIMENTAL, description="Drug X 200 mg orally once daily", size=200),
                StudyArmInput(name="Placebo", type=ArmType.PLACEBO_COMPARATOR, description="Matching placebo orally once daily", size=200),
            ],
            study_duration=24,
            duration_unit=DurationUnit.MONTHS,
            treatment_duration=12,
            treatment_duration_unit=DurationUnit.MONTHS,
            follow_up_duration=12,
            follow_up_duration_unit=DurationUnit.MONTHS,
        ),
        population=PopulationInput(
            target_population_description="Adults with histologically confirmed advanced (Stage IIIB/IV) NSCLC expressing the XYZ biomarker",
            min_age=18,
            max_age=80,
            sex="All",
            target_sample_size=400,
            criteria=[
                EligibilityCriterionInput(type=CriterionType.INCLUSION, description="Age 18-80 years at the time of informed consent", category="Age"),
                EligibilityCriterionInput(type=CriterionType.INCLUSION, description="Histologically or cytologically confirmed NSCLC, Stage IIIB or IV", category="Disease"),
                EligibilityCriterionInput(type=CriterionType.INCLUSION, description="Documented XYZ biomarker-positive status by validated assay", category="Biomarker"),
                EligibilityCriterionInput(type=CriterionType.INCLUSION, description="ECOG performance status 0 or 1", category="Performance"),
                EligibilityCriterionInput(type=CriterionType.INCLUSION, description="Adequate organ function as defined by protocol-specified laboratory values", category="Laboratory"),
                EligibilityCriterionInput(type=CriterionType.EXCLUSION, description="Prior treatment with any XYZ kinase inhibitor", category="Prior Therapy"),
                EligibilityCriterionInput(type=CriterionType.EXCLUSION, description="Active central nervous system metastases unless treated and stable for at least 4 weeks", category="CNS"),
                EligibilityCriterionInput(type=CriterionType.EXCLUSION, description="Known hypersensitivity to Drug X or any excipient", category="Allergy"),
                EligibilityCriterionInput(type=CriterionType.EXCLUSION, description="Pregnant or breastfeeding women", category="Reproductive"),
            ],
        ),
        interventions=[
            InterventionInput(
                name="Drug X",
                type=InterventionType.DRUG,
                description="Novel selective XYZ kinase inhibitor",
                dose="200 mg",
                route=RouteOfAdministration.ORAL,
                frequency="Once daily",
                duration="Until disease progression or unacceptable toxicity",
            ),
            InterventionInput(
                name="Placebo",
                type=InterventionType.DRUG,
                description="Matching placebo",
                dose="N/A",
                route=RouteOfAdministration.ORAL,
                frequency="Once daily",
                duration="Until disease progression or unacceptable toxicity",
            ),
        ],
        statistical_considerations=StatisticalConsiderations(
            sample_size_justification=(
                "A sample size of 400 patients (200 per arm) provides 90% power to detect a hazard ratio "
                "of 0.70 for PFS at a two-sided significance level of 0.05, assuming a median PFS of "
                "4.0 months in the placebo arm and 5.7 months in the Drug X arm."
            ),
            primary_analysis_method="Stratified log-rank test with Kaplan-Meier estimation of survival curves",
            significance_level=0.05,
            power=0.90,
            interim_analysis=True,
            interim_analysis_details="One interim analysis for futility is planned at 50% of PFS events using the Lan-DeMets alpha-spending function with O'Brien-Fleming boundaries.",
            missing_data_handling="Multiple imputation for missing covariate data; sensitivity analyses using tipping point approach.",
        ),
        safety=SafetyMonitoring(
            adverse_event_reporting="All adverse events will be collected from the time of informed consent through 30 days after the last dose of study intervention, graded per CTCAE v5.0.",
            serious_adverse_event_process="SAEs must be reported to the sponsor within 24 hours of investigator awareness. Follow-up reports should be submitted within 5 calendar days.",
            data_safety_monitoring_board=True,
            dsmb_details="An independent DSMB comprising two oncologists, one biostatistician, and one patient advocate will review unblinded safety data every 6 months.",
            stopping_rules="The study may be stopped for futility at the interim analysis if the conditional power falls below 20%. The DSMB may recommend stopping for safety at any time.",
        ),
    )


@pytest.fixture
def sample_study_data(sample_study_input: StudyInput) -> dict:
    """Convert sample input to the dict format used by ProtocolGenerator."""
    si = sample_study_input
    ident = si.identification
    rat = si.rationale
    des = si.design

    return {
        "id": "test-study-id-001",
        "title": ident.title,
        "short_title": ident.short_title,
        "protocol_id": ident.protocol_id,
        "version": ident.version,
        "version_date": str(ident.version_date),
        "sponsor": ident.sponsor,
        "phase": ident.phase.value,
        "study_type": ident.study_type.value,
        "therapeutic_area": ident.therapeutic_area,
        "indication": ident.indication,
        "status": "Draft",
        "rationale": {
            "disease_background": rat.disease_background,
            "current_treatment": rat.current_treatment,
            "unmet_need": rat.unmet_need,
            "mechanism_of_action": rat.mechanism_of_action,
            "prior_studies_summary": rat.prior_studies_summary,
            "study_rationale": rat.study_rationale,
        },
        "design": {
            "randomization": des.randomization.value,
            "blinding": des.blinding.value,
            "allocation_ratio": "",
            "number_of_arms": des.number_of_arms,
            "study_duration": des.study_duration,
            "duration_unit": des.duration_unit.value,
            "treatment_duration": des.treatment_duration,
            "treatment_duration_unit": des.treatment_duration_unit.value,
            "follow_up_duration": des.follow_up_duration,
            "follow_up_duration_unit": des.follow_up_duration_unit.value,
            "adaptive_design": des.adaptive_design,
            "adaptive_design_details": "",
        },
        "arms": [
            {"name": a.name, "type": a.type.value, "description": a.description, "size": a.size}
            for a in des.arms
        ],
        "objectives": [
            {"type": o.type.value, "description": o.description}
            for o in si.objectives_and_endpoints.objectives
        ],
        "endpoints": [
            {"type": e.type.value, "description": e.description, "measurement": e.measurement, "timepoint": e.timepoint}
            for e in si.objectives_and_endpoints.endpoints
        ],
        "population": {
            "target_population_description": si.population.target_population_description,
            "min_age": si.population.min_age,
            "max_age": si.population.max_age,
            "sex": si.population.sex,
            "target_sample_size": si.population.target_sample_size,
        },
        "criteria": [
            {"type": c.type.value, "description": c.description, "category": c.category}
            for c in si.population.criteria
        ],
        "interventions": [
            {"name": i.name, "type": i.type.value, "description": i.description, "dose": i.dose, "route": i.route.value if i.route else "", "frequency": i.frequency, "duration": i.duration}
            for i in si.interventions
        ],
        "statistical_plan": {
            "sample_size_justification": si.statistical_considerations.sample_size_justification,
            "primary_analysis_method": si.statistical_considerations.primary_analysis_method,
            "significance_level": si.statistical_considerations.significance_level,
            "power": si.statistical_considerations.power,
            "interim_analysis": si.statistical_considerations.interim_analysis,
            "interim_analysis_details": si.statistical_considerations.interim_analysis_details,
            "missing_data_handling": si.statistical_considerations.missing_data_handling,
        },
        "safety_plan": {
            "adverse_event_reporting": si.safety.adverse_event_reporting,
            "serious_adverse_event_process": si.safety.serious_adverse_event_process,
            "data_safety_monitoring_board": si.safety.data_safety_monitoring_board,
            "dsmb_details": si.safety.dsmb_details,
            "stopping_rules": si.safety.stopping_rules,
        },
    }
