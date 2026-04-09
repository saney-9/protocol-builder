"""Protocol generation engine — rule-based content generation.

Transforms structured study data (retrieved from the graph database)
into a complete clinical protocol document following ICH M11 structure.
"""

from datetime import date

from app.models.protocol import ProtocolDocument, ProtocolSection
from app.services.template_engine import TemplateEngine


class ProtocolGenerator:
    """Generates a complete clinical protocol from structured study data."""

    def __init__(self):
        self.template_engine = TemplateEngine()

    def generate(self, study_data: dict) -> ProtocolDocument:
        """Generate a full protocol document from the study graph data."""
        sections: list[ProtocolSection] = []

        generator_map = {
            "title_page": self._gen_title_page,
            "synopsis": self._gen_synopsis,
            "table_of_contents": self._gen_toc,
            "abbreviations": self._gen_abbreviations,
            "introduction": self._gen_introduction,
            "rationale_background": self._gen_rationale,
            "objectives_endpoints": self._gen_objectives_endpoints,
            "study_design": self._gen_study_design,
            "study_population": self._gen_study_population,
            "study_intervention": self._gen_study_intervention,
            "concomitant_therapy": self._gen_concomitant_therapy,
            "discontinuation": self._gen_discontinuation,
            "assessments_procedures": self._gen_assessments,
            "statistical_considerations": self._gen_statistics,
            "safety_reporting": self._gen_safety,
            "quality_management": self._gen_quality_management,
            "regulatory_ethics": self._gen_regulatory_ethics,
            "references": self._gen_references,
            "appendices": self._gen_appendices,
        }

        for section_def in self.template_engine.get_sections():
            generator = generator_map.get(section_def.key)
            if generator:
                content, subsections = generator(study_data)
                sections.append(
                    ProtocolSection(
                        number=section_def.number,
                        title=section_def.title,
                        content=content,
                        subsections=subsections,
                    )
                )

        return ProtocolDocument(
            study_id=study_data.get("id", ""),
            protocol_id=study_data.get("protocol_id", ""),
            title=study_data.get("title", ""),
            version=study_data.get("version", "1.0"),
            sections=sections,
        )

    # ── Section Generators ────────────────────────────────────────────────
    # Each returns (content: str, subsections: list[ProtocolSection])

    def _gen_title_page(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        content = (
            f"Protocol Title: {d.get('title', '')}\n\n"
            f"Protocol Identifier: {d.get('protocol_id', '')}\n\n"
            f"Short Title: {d.get('short_title', d.get('title', ''))}\n\n"
            f"Version: {d.get('version', '1.0')}\n\n"
            f"Version Date: {d.get('version_date', str(date.today()))}\n\n"
            f"Sponsor: {d.get('sponsor', '')}\n\n"
            f"Study Phase: {d.get('phase', '')}\n\n"
            f"Therapeutic Area: {d.get('therapeutic_area', '')}\n\n"
            f"Indication: {d.get('indication', '')}\n\n"
            f"Study Type: {d.get('study_type', 'Interventional')}\n\n"
            f"Document Status: {d.get('status', 'Draft')}\n\n"
            "CONFIDENTIAL\n"
            "This document is the confidential and proprietary information of the sponsor. "
            "Any unauthorized use, disclosure, or distribution is prohibited."
        )
        return content, []

    def _gen_synopsis(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        design = d.get("design", {})
        pop = d.get("population", {})
        interventions = d.get("interventions", [])
        objectives = d.get("objectives", [])
        endpoints = d.get("endpoints", [])

        primary_obj = next(
            (o["description"] for o in objectives if o.get("type") == "Primary"),
            "Not specified",
        )
        primary_ep = next(
            (e["description"] for e in endpoints if e.get("type") == "Primary"),
            "Not specified",
        )
        intv_names = ", ".join(i.get("name", "") for i in interventions) or "Not specified"

        content = (
            f"Protocol Title: {d.get('title', '')}\n\n"
            f"Protocol Number: {d.get('protocol_id', '')}\n\n"
            f"Phase: {d.get('phase', '')}\n\n"
            f"Indication: {d.get('indication', '')}\n\n"
            f"Sponsor: {d.get('sponsor', '')}\n\n"
            f"Study Design: This is a {d.get('phase', '')} "
            f"{design.get('randomization', '').lower()}-randomized, "
            f"{design.get('blinding', '').lower()}, "
            f"{design.get('number_of_arms', 2)}-arm "
            f"{d.get('study_type', 'interventional').lower()} study.\n\n"
            f"Study Duration: {design.get('study_duration', '')} {design.get('duration_unit', '')}\n\n"
            f"Study Population: {pop.get('target_population_description', 'Not specified')}\n\n"
            f"Sample Size: Approximately {pop.get('target_sample_size', 'N/A')} participants\n\n"
            f"Study Intervention(s): {intv_names}\n\n"
            f"Primary Objective: {primary_obj}\n\n"
            f"Primary Endpoint: {primary_ep}\n\n"
            f"Statistical Analysis: "
            f"{d.get('statistical_plan', {}).get('primary_analysis_method', 'To be defined')}"
        )
        return content, []

    def _gen_toc(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        content = "[Table of Contents will be auto-generated in the final document.]"
        return content, []

    def _gen_abbreviations(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        abbreviations = {
            "AE": "Adverse Event",
            "CI": "Confidence Interval",
            "CRF": "Case Report Form",
            "DSMB": "Data Safety Monitoring Board",
            "EC": "Ethics Committee",
            "eCRF": "Electronic Case Report Form",
            "GCP": "Good Clinical Practice",
            "ICF": "Informed Consent Form",
            "ICH": "International Council for Harmonisation",
            "IRB": "Institutional Review Board",
            "ITT": "Intent-to-Treat",
            "PP": "Per-Protocol",
            "SAE": "Serious Adverse Event",
            "SOA": "Schedule of Activities",
            "SOP": "Standard Operating Procedure",
            "SUSAR": "Suspected Unexpected Serious Adverse Reaction",
        }
        lines = [f"{abbr}\t{full}" for abbr, full in sorted(abbreviations.items())]
        content = "\n".join(lines)
        return content, []

    def _gen_introduction(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        content = (
            f"This document describes the protocol for a {d.get('phase', '')} "
            f"clinical study designed to evaluate {d.get('indication', 'the target condition')}. "
            f"The study is sponsored by {d.get('sponsor', '')} "
            f"and will be conducted in accordance with the principles of Good Clinical Practice (GCP) "
            f"as defined by the International Council for Harmonisation (ICH) E6(R2) guideline, "
            f"applicable regulatory requirements, and ethical principles derived from the "
            f"Declaration of Helsinki.\n\n"
            f"This study is classified as a {d.get('study_type', 'interventional')} trial "
            f"in the therapeutic area of {d.get('therapeutic_area', '')}."
        )
        return content, []

    def _gen_rationale(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        rat = d.get("rationale", {})
        subsections = []

        subsections.append(ProtocolSection(
            number="6.1",
            title="Disease Background",
            content=rat.get("disease_background", "Not provided."),
        ))

        if rat.get("current_treatment"):
            subsections.append(ProtocolSection(
                number="6.2",
                title="Current Treatment Landscape",
                content=(
                    f"The current standard of care for {d.get('indication', 'this condition')} "
                    f"includes the following: {rat['current_treatment']}"
                ),
            ))

        if rat.get("unmet_need"):
            subsections.append(ProtocolSection(
                number="6.3",
                title="Unmet Medical Need",
                content=rat["unmet_need"],
            ))

        subsections.append(ProtocolSection(
            number="6.4",
            title="Mechanism of Action",
            content=rat.get("mechanism_of_action", "Not provided."),
        ))

        if rat.get("prior_studies_summary"):
            subsections.append(ProtocolSection(
                number="6.5",
                title="Summary of Prior Studies",
                content=rat["prior_studies_summary"],
            ))

        subsections.append(ProtocolSection(
            number="6.6",
            title="Study Rationale",
            content=rat.get("study_rationale", "Not provided."),
        ))

        content = (
            f"This section provides the scientific background and rationale for conducting "
            f"this study in patients with {d.get('indication', 'the target indication')}."
        )
        return content, subsections

    def _gen_objectives_endpoints(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        objectives = d.get("objectives", [])
        endpoints = d.get("endpoints", [])

        subsections = []

        # Objectives
        obj_content = ""
        for obj_type in ["Primary", "Secondary", "Exploratory"]:
            typed_objs = [o for o in objectives if o.get("type") == obj_type]
            if typed_objs:
                obj_content += f"\n{obj_type} Objective(s):\n"
                for i, o in enumerate(typed_objs, 1):
                    obj_content += f"  {i}. {o['description']}\n"

        subsections.append(ProtocolSection(
            number="7.1",
            title="Study Objectives",
            content=obj_content.strip() or "No objectives specified.",
        ))

        # Endpoints
        ep_content = ""
        for ep_type in ["Primary", "Secondary", "Exploratory", "Safety"]:
            typed_eps = [e for e in endpoints if e.get("type") == ep_type]
            if typed_eps:
                ep_content += f"\n{ep_type} Endpoint(s):\n"
                for i, e in enumerate(typed_eps, 1):
                    desc = e["description"]
                    if e.get("measurement"):
                        desc += f", measured by {e['measurement']}"
                    if e.get("timepoint"):
                        desc += f" at {e['timepoint']}"
                    ep_content += f"  {i}. {desc}\n"

        subsections.append(ProtocolSection(
            number="7.2",
            title="Study Endpoints",
            content=ep_content.strip() or "No endpoints specified.",
        ))

        content = (
            "The study objectives and corresponding endpoints are described below. "
            "Each objective is linked to one or more measurable endpoints."
        )
        return content, subsections

    def _gen_study_design(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        design = d.get("design", {})
        arms = d.get("arms", [])
        subsections = []

        # Overall design
        randomization = design.get("randomization", "None")
        blinding = design.get("blinding", "Open-label")
        n_arms = design.get("number_of_arms", 2)
        duration = design.get("study_duration", "")
        duration_unit = design.get("duration_unit", "")

        design_desc = (
            f"This is a {d.get('phase', '')} "
            f"{randomization.lower()}-randomized, "
            f"{blinding.lower()}, "
            f"{n_arms}-arm "
            f"{d.get('study_type', 'interventional').lower()} study "
            f"in patients with {d.get('indication', 'the target indication')}."
        )
        if design.get("allocation_ratio"):
            design_desc += (
                f" Participants will be randomized in a {design['allocation_ratio']} ratio."
            )
        design_desc += (
            f"\n\nThe total study duration per participant is expected to be approximately "
            f"{duration} {duration_unit.lower()}."
        )
        if design.get("treatment_duration"):
            design_desc += (
                f" The treatment period will be {design['treatment_duration']} "
                f"{design.get('treatment_duration_unit', '').lower()}."
            )
        if design.get("follow_up_duration"):
            design_desc += (
                f" The follow-up period will be {design['follow_up_duration']} "
                f"{design.get('follow_up_duration_unit', '').lower()}."
            )

        subsections.append(ProtocolSection(
            number="8.1",
            title="Overall Study Design",
            content=design_desc,
        ))

        # Study Arms
        if arms:
            arm_content = "The study will include the following treatment arms:\n\n"
            for i, arm in enumerate(arms, 1):
                arm_content += (
                    f"Arm {i}: {arm.get('name', 'Unnamed')}\n"
                    f"  Type: {arm.get('type', 'Not specified')}\n"
                    f"  Description: {arm.get('description', 'Not specified')}\n"
                )
                if arm.get("size"):
                    arm_content += f"  Planned enrollment: {arm['size']} participants\n"
                arm_content += "\n"
            subsections.append(ProtocolSection(
                number="8.2",
                title="Study Arms",
                content=arm_content.strip(),
            ))

        # Adaptive design
        if design.get("adaptive_design"):
            subsections.append(ProtocolSection(
                number="8.3",
                title="Adaptive Design Features",
                content=(
                    f"This study incorporates an adaptive design. "
                    f"{design.get('adaptive_design_details', 'Details to be provided.')}"
                ),
            ))

        content = "This section describes the overall study design, treatment arms, and study schema."
        return content, subsections

    def _gen_study_population(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        pop = d.get("population", {})
        criteria = d.get("criteria", [])
        subsections = []

        # Overview
        overview = (
            f"The target population for this study consists of "
            f"{pop.get('target_population_description', 'adults')}. "
            f"Approximately {pop.get('target_sample_size', 'N/A')} participants "
            f"will be enrolled."
        )
        age_range_parts = []
        if pop.get("min_age"):
            age_range_parts.append(f"{pop['min_age']} years")
        if pop.get("max_age") and pop["max_age"] < 120:
            age_range_parts.append(f"{pop['max_age']} years")
        if age_range_parts:
            overview += f"\n\nAge range: {' to '.join(age_range_parts)}."
        if pop.get("sex") and pop["sex"] != "All":
            overview += f"\nSex: {pop['sex']} participants only."

        subsections.append(ProtocolSection(
            number="9.1",
            title="Target Population",
            content=overview,
        ))

        # Inclusion criteria
        inclusion = [c for c in criteria if c.get("type") == "Inclusion"]
        if inclusion:
            inc_content = (
                "Participants must meet ALL of the following criteria to be eligible:\n\n"
            )
            for i, c in enumerate(inclusion, 1):
                inc_content += f"  {i}. {c['description']}\n"
            subsections.append(ProtocolSection(
                number="9.2",
                title="Inclusion Criteria",
                content=inc_content.strip(),
            ))

        # Exclusion criteria
        exclusion = [c for c in criteria if c.get("type") == "Exclusion"]
        if exclusion:
            exc_content = (
                "Participants meeting ANY of the following criteria will be excluded:\n\n"
            )
            for i, c in enumerate(exclusion, 1):
                exc_content += f"  {i}. {c['description']}\n"
            subsections.append(ProtocolSection(
                number="9.3",
                title="Exclusion Criteria",
                content=exc_content.strip(),
            ))

        content = (
            "This section describes the study population, including eligibility criteria "
            "that must be met for enrollment."
        )
        return content, subsections

    def _gen_study_intervention(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        interventions = d.get("interventions", [])
        subsections = []

        for i, intv in enumerate(interventions, 1):
            details = f"Name: {intv.get('name', 'Not specified')}\n"
            details += f"Type: {intv.get('type', 'Not specified')}\n"
            if intv.get("description"):
                details += f"Description: {intv['description']}\n"
            if intv.get("dose"):
                details += f"Dose: {intv['dose']}\n"
            if intv.get("route"):
                details += f"Route of Administration: {intv['route']}\n"
            if intv.get("frequency"):
                details += f"Frequency: {intv['frequency']}\n"
            if intv.get("duration"):
                details += f"Duration of Treatment: {intv['duration']}\n"

            subsections.append(ProtocolSection(
                number=f"10.{i}",
                title=f"Intervention: {intv.get('name', f'Intervention {i}')}",
                content=details.strip(),
            ))

        content = (
            "This section describes the study intervention(s) in detail, "
            "including dose, route of administration, and treatment regimen."
        )
        return content, subsections

    def _gen_concomitant_therapy(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        content = (
            "Concomitant medications and therapies will be recorded throughout the study. "
            "Medications necessary for the participant's welfare may be administered at "
            "the discretion of the investigator.\n\n"
            "Prohibited therapies during the study period include other investigational "
            "agents and therapies that may interfere with the study intervention or "
            "confound the assessment of study endpoints.\n\n"
            "All concomitant medications taken during the study will be documented in "
            "the case report form (CRF), including the drug name, indication, dose, "
            "route, and dates of administration."
        )
        return content, []

    def _gen_discontinuation(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        subsections = []

        subsections.append(ProtocolSection(
            number="12.1",
            title="Discontinuation of Study Intervention",
            content=(
                "A participant may discontinue study intervention for any of the "
                "following reasons:\n\n"
                "  1. Adverse event(s) that, in the judgment of the investigator, "
                "require discontinuation\n"
                "  2. Participant request or withdrawal of consent\n"
                "  3. Protocol deviation requiring discontinuation\n"
                "  4. Disease progression or lack of efficacy\n"
                "  5. Pregnancy\n"
                "  6. Lost to follow-up\n"
                "  7. Sponsor decision\n\n"
                "Efforts should be made to perform all end-of-treatment assessments "
                "for participants who discontinue study intervention."
            ),
        ))

        subsections.append(ProtocolSection(
            number="12.2",
            title="Participant Withdrawal from Study",
            content=(
                "Participants have the right to withdraw from the study at any time "
                "for any reason without prejudice to their future medical care. "
                "The investigator should make every effort to obtain the reason for "
                "withdrawal and complete all final assessments.\n\n"
                "Data collected prior to withdrawal will be retained and included "
                "in the study analysis unless the participant specifically requests "
                "otherwise."
            ),
        ))

        content = (
            "This section outlines the criteria and procedures for discontinuation "
            "of study intervention and participant withdrawal."
        )
        return content, subsections

    def _gen_assessments(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        endpoints = d.get("endpoints", [])
        design = d.get("design", {})
        subsections = []

        # Efficacy assessments
        efficacy_eps = [e for e in endpoints if e.get("type") in ("Primary", "Secondary", "Exploratory")]
        if efficacy_eps:
            eff_content = "The following efficacy assessments will be performed:\n\n"
            for i, e in enumerate(efficacy_eps, 1):
                eff_content += f"  {i}. {e['description']}"
                if e.get("measurement"):
                    eff_content += f" — assessed by {e['measurement']}"
                if e.get("timepoint"):
                    eff_content += f" at {e['timepoint']}"
                eff_content += "\n"
            subsections.append(ProtocolSection(
                number="13.1",
                title="Efficacy Assessments",
                content=eff_content.strip(),
            ))

        # Safety assessments
        safety_eps = [e for e in endpoints if e.get("type") == "Safety"]
        safety_content = (
            "Safety assessments will include:\n\n"
            "  1. Monitoring of adverse events and serious adverse events\n"
            "  2. Physical examinations\n"
            "  3. Vital sign measurements\n"
            "  4. Clinical laboratory evaluations (hematology, chemistry, urinalysis)\n"
            "  5. Electrocardiograms (ECGs), as applicable\n"
        )
        if safety_eps:
            safety_content += "\nAdditional safety endpoints:\n"
            for i, e in enumerate(safety_eps, 1):
                safety_content += f"  {i}. {e['description']}\n"
        subsections.append(ProtocolSection(
            number="13.2",
            title="Safety Assessments",
            content=safety_content.strip(),
        ))

        # Schedule of Activities
        epochs = d.get("epochs", [])
        if epochs:
            soa_content = "Schedule of Activities (SOA)\n\n"
            for epoch in sorted(epochs, key=lambda e: e.get("sequence_order", 0)):
                ep_dur = epoch.get("duration", "")
                ep_unit = epoch.get("duration_unit", "")
                dur_str = f" ({ep_dur} {ep_unit.lower()})" if ep_dur else ""
                soa_content += f"Epoch: {epoch['name']} [{epoch.get('type', '')}]{dur_str}\n"
                for enc in epoch.get("encounters", []):
                    window = f" (Window: {enc['visit_window']})" if enc.get("visit_window") else ""
                    soa_content += f"  Visit: {enc['name']}{window}\n"
                    for act in enc.get("activities", []):
                        cond = " [conditional]" if act.get("is_conditional") else ""
                        soa_content += f"    - {act['name']} ({act.get('type', '')}){cond}\n"
                soa_content += "\n"

            # Study cells matrix summary
            cells = d.get("study_cells", [])
            if cells:
                soa_content += "Study Design Matrix (Arm x Epoch):\n"
                for cell in cells:
                    desc = f": {cell['description']}" if cell.get("description") else ""
                    soa_content += f"  {cell['arm_name']} x {cell['epoch_name']}{desc}\n"
        else:
            duration = design.get("study_duration", "N/A")
            duration_unit = design.get("duration_unit", "")
            soa_content = (
                "A detailed Schedule of Activities (SOA) is provided in the Appendix. "
                f"The SOA covers the entire study period of {duration} {duration_unit.lower()}, "
                "including screening, treatment, and follow-up phases.\n\n"
                "The SOA specifies the timing of all study visits, procedures, and assessments."
            )
        subsections.append(ProtocolSection(
            number="13.3",
            title="Schedule of Activities",
            content=soa_content,
        ))

        content = (
            "This section describes all efficacy, safety, and other assessments to be "
            "performed during the study, along with the schedule of activities."
        )
        return content, subsections

    def _gen_statistics(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        stat = d.get("statistical_plan", {})
        pop = d.get("population", {})
        subsections = []

        # Sample Size
        subsections.append(ProtocolSection(
            number="14.1",
            title="Sample Size Determination",
            content=(
                f"A total of approximately {pop.get('target_sample_size', 'N/A')} "
                f"participants will be enrolled in this study.\n\n"
                f"Sample size justification: {stat.get('sample_size_justification', 'Not provided.')}\n\n"
                f"The sample size calculation is based on a significance level of "
                f"{stat.get('significance_level', 0.05)} (two-sided) and a statistical "
                f"power of {stat.get('power', 0.80) * 100:.0f}%."
            ),
        ))

        # Analysis Populations
        subsections.append(ProtocolSection(
            number="14.2",
            title="Analysis Populations",
            content=(
                "The following analysis populations will be defined:\n\n"
                "Intent-to-Treat (ITT) Population: All randomized participants, "
                "analyzed according to their assigned treatment group.\n\n"
                "Per-Protocol (PP) Population: All participants who complete the "
                "study without major protocol deviations.\n\n"
                "Safety Population: All participants who receive at least one dose "
                "of study intervention."
            ),
        ))

        # Statistical Methods
        methods_content = (
            f"Primary Analysis: {stat.get('primary_analysis_method', 'Not specified.')}\n\n"
            f"The primary analysis will be performed at a two-sided significance "
            f"level of {stat.get('significance_level', 0.05)}."
        )
        if stat.get("missing_data_handling"):
            methods_content += (
                f"\n\nHandling of Missing Data: {stat['missing_data_handling']}"
            )
        subsections.append(ProtocolSection(
            number="14.3",
            title="Statistical Methods",
            content=methods_content,
        ))

        # Interim Analysis
        if stat.get("interim_analysis"):
            subsections.append(ProtocolSection(
                number="14.4",
                title="Interim Analysis",
                content=(
                    f"An interim analysis is planned for this study.\n\n"
                    f"{stat.get('interim_analysis_details', 'Details to be provided.')}"
                ),
            ))

        content = (
            "This section describes the statistical methods and considerations "
            "for the analysis of study data."
        )
        return content, subsections

    def _gen_safety(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        safety = d.get("safety_plan", {})
        subsections = []

        subsections.append(ProtocolSection(
            number="15.1",
            title="Adverse Event Reporting",
            content=(
                f"{safety.get('adverse_event_reporting', 'Standard adverse event reporting per ICH E6(R2) guidelines.')}\n\n"
                "An adverse event (AE) is any untoward medical occurrence in a participant "
                "administered a study intervention, which does not necessarily have a causal "
                "relationship with the treatment.\n\n"
                "All AEs observed or reported during the study will be recorded on the CRF, "
                "including the event description, date of onset, severity, relationship to "
                "study intervention, action taken, and outcome."
            ),
        ))

        sae_content = (
            "A serious adverse event (SAE) is any adverse event that:\n\n"
            "  1. Results in death\n"
            "  2. Is life-threatening\n"
            "  3. Requires inpatient hospitalization or prolongation of existing hospitalization\n"
            "  4. Results in persistent or significant disability or incapacity\n"
            "  5. Is a congenital anomaly or birth defect\n"
            "  6. Is an important medical event\n\n"
            "All SAEs must be reported to the sponsor within 24 hours of the "
            "investigator becoming aware of the event."
        )
        if safety.get("serious_adverse_event_process"):
            sae_content += f"\n\n{safety['serious_adverse_event_process']}"
        subsections.append(ProtocolSection(
            number="15.2",
            title="Serious Adverse Event Reporting",
            content=sae_content,
        ))

        if safety.get("data_safety_monitoring_board"):
            dsmb_content = (
                "An independent Data Safety Monitoring Board (DSMB) will be established "
                "for this study to monitor participant safety and evaluate the "
                "benefit-risk profile."
            )
            if safety.get("dsmb_details"):
                dsmb_content += f"\n\n{safety['dsmb_details']}"
            subsections.append(ProtocolSection(
                number="15.3",
                title="Data Safety Monitoring Board",
                content=dsmb_content,
            ))

        if safety.get("stopping_rules"):
            subsections.append(ProtocolSection(
                number="15.4",
                title="Stopping Rules",
                content=safety["stopping_rules"],
            ))

        content = (
            "This section describes the safety reporting requirements and monitoring "
            "plan for the study."
        )
        return content, subsections

    def _gen_quality_management(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        content = (
            "The sponsor will implement a quality management system that is "
            "proportionate to the risks inherent in the trial and the importance "
            "of the information collected.\n\n"
            "Quality management will include:\n\n"
            "  1. Critical process and data identification\n"
            "  2. Risk identification and assessment\n"
            "  3. Risk control (mitigation and acceptance)\n"
            "  4. Risk communication\n"
            "  5. Risk review\n"
            "  6. Quality tolerance limits for critical data and processes\n\n"
            "Source data verification, monitoring visits, and data review will be "
            "conducted in accordance with the monitoring plan."
        )
        return content, []

    def _gen_regulatory_ethics(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        subsections = []

        subsections.append(ProtocolSection(
            number="17.1",
            title="Regulatory Compliance",
            content=(
                "This study will be conducted in compliance with the protocol, "
                "ICH E6(R2) Good Clinical Practice guidelines, applicable regulatory "
                "requirements, and the ethical principles of the Declaration of Helsinki.\n\n"
                "The protocol, informed consent form, and any other relevant documents "
                "will be submitted to the appropriate institutional review board (IRB) "
                "or independent ethics committee (IEC) for review and approval prior "
                "to study initiation."
            ),
        ))

        subsections.append(ProtocolSection(
            number="17.2",
            title="Informed Consent",
            content=(
                "Written informed consent will be obtained from each participant "
                "(or their legally authorized representative) before any study-specific "
                "procedures are performed.\n\n"
                "The informed consent process will ensure that participants are fully "
                "informed about the nature, purpose, potential risks and benefits of "
                "the study, and their rights as research participants."
            ),
        ))

        subsections.append(ProtocolSection(
            number="17.3",
            title="Data Privacy and Confidentiality",
            content=(
                "Participant confidentiality will be maintained throughout the study. "
                "Each participant will be identified by a unique subject identification "
                "number. All study data will be handled in accordance with applicable "
                "data protection regulations.\n\n"
                "Access to participant-level data will be restricted to authorized "
                "study personnel only."
            ),
        ))

        content = (
            "This section describes regulatory, ethical, and study oversight requirements."
        )
        return content, subsections

    def _gen_references(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        content = (
            "1. ICH E6(R2) Guideline for Good Clinical Practice. International "
            "Council for Harmonisation, 2016.\n\n"
            "2. World Medical Association. Declaration of Helsinki: Ethical "
            "Principles for Medical Research Involving Human Subjects, 2013.\n\n"
            "3. ICH M11 Clinical Electronic Structured Harmonised Protocol "
            "(CeSHarP). International Council for Harmonisation.\n\n"
            "4. SPIRIT 2013 Statement: Defining Standard Protocol Items for "
            "Clinical Trials. Chan AW, et al. Ann Intern Med. 2013;158(3):200-207.\n\n"
            "[Additional study-specific references to be added as applicable.]"
        )
        return content, []

    def _gen_appendices(self, d: dict) -> tuple[str, list[ProtocolSection]]:
        subsections = []
        subsections.append(ProtocolSection(
            number="19.1",
            title="Schedule of Activities",
            content="[Detailed Schedule of Activities table to be inserted.]",
        ))
        subsections.append(ProtocolSection(
            number="19.2",
            title="Investigator Signature Page",
            content=(
                "By signing below, I confirm that I have read and understand this "
                "protocol and agree to conduct the study in accordance with the "
                "protocol, ICH GCP guidelines, and applicable regulations.\n\n"
                "Principal Investigator:\n\n"
                "Signature: ________________________\n\n"
                "Name: ________________________\n\n"
                "Date: ________________________"
            ),
        ))

        content = "The following appendices are included as part of this protocol."
        return content, subsections
