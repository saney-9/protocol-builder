"""Streamlit frontend for the Clinical Protocol Generation Tool.

Provides a guided multi-step form for entering study data, validating
against SPIRIT checklist, generating protocols, and exporting to Word.
"""

import json
from datetime import date
from pathlib import Path

import requests
import streamlit as st

API_BASE = "http://localhost:8000/api/v1"

# ── Page Config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Clinical Protocol Generator",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Session State Init ────────────────────────────────────────────────────────

STEPS = [
    "Study Identification",
    "Scientific Rationale",
    "Objectives & Endpoints",
    "Study Design",
    "Study Population",
    "Interventions",
    "Statistical Considerations",
    "Safety Monitoring",
    "Review & Generate",
]

if "step" not in st.session_state:
    st.session_state.step = 0
if "study_data" not in st.session_state:
    st.session_state.study_data = {}
if "generated_protocol" not in st.session_state:
    st.session_state.generated_protocol = None
if "validation_report" not in st.session_state:
    st.session_state.validation_report = None


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🧬 Protocol Generator")
    st.caption("ICH M11 · SPIRIT · USDM")
    st.divider()

    st.subheader("Progress")
    for i, step_name in enumerate(STEPS):
        if i < st.session_state.step:
            st.markdown(f"✅ {step_name}")
        elif i == st.session_state.step:
            st.markdown(f"▶️ **{step_name}**")
        else:
            st.markdown(f"⬜ {step_name}")

    st.divider()

    # API status
    try:
        resp = requests.get("http://localhost:8000/health", timeout=3)
        health = resp.json()
        if health.get("database") == "connected":
            st.success("API & Database: Connected")
        else:
            st.warning("API up, Database disconnected")
    except Exception:
        st.error("API not reachable (start the backend)")


# ── Navigation Helpers ────────────────────────────────────────────────────────

def next_step():
    st.session_state.step = min(st.session_state.step + 1, len(STEPS) - 1)

def prev_step():
    st.session_state.step = max(st.session_state.step - 1, 0)

def nav_buttons():
    col1, col2, col3 = st.columns([1, 6, 1])
    with col1:
        if st.session_state.step > 0:
            st.button("← Back", on_click=prev_step, use_container_width=True)
    with col3:
        if st.session_state.step < len(STEPS) - 1:
            st.button("Next →", on_click=next_step, use_container_width=True)


# ── Step 0: Study Identification ─────────────────────────────────────────────

def step_identification():
    st.header("1. Study Identification")
    st.caption("Provide basic identifying information for the clinical study.")

    d = st.session_state.study_data.get("identification", {})

    with st.form("identification_form"):
        title = st.text_area("Protocol Title *", value=d.get("title", ""), height=80,
                             help="Full descriptive title identifying design, population, and interventions")
        short_title = st.text_input("Short Title", value=d.get("short_title", ""))
        
        col1, col2 = st.columns(2)
        with col1:
            protocol_id = st.text_input("Protocol ID *", value=d.get("protocol_id", ""),
                                        placeholder="e.g., SPONSOR-DRUG-001")
            sponsor = st.text_input("Sponsor *", value=d.get("sponsor", ""))
            phase = st.selectbox("Study Phase *",
                                 ["Phase I", "Phase I/II", "Phase II", "Phase II/III",
                                  "Phase III", "Phase IIIb", "Phase IV"],
                                 index=["Phase I", "Phase I/II", "Phase II", "Phase II/III",
                                        "Phase III", "Phase IIIb", "Phase IV"].index(d.get("phase", "Phase III")))
        with col2:
            therapeutic_area = st.text_input("Therapeutic Area *", value=d.get("therapeutic_area", ""),
                                             placeholder="e.g., Oncology")
            indication = st.text_input("Indication *", value=d.get("indication", ""),
                                       placeholder="e.g., Non-Small Cell Lung Cancer")
            study_type = st.selectbox("Study Type *", ["Interventional", "Expanded Access"],
                                      index=0)

        submitted = st.form_submit_button("Save & Continue", type="primary", use_container_width=True)
        if submitted:
            if not title or not protocol_id or not sponsor or not therapeutic_area or not indication:
                st.error("Please fill in all required fields (*).")
            else:
                st.session_state.study_data["identification"] = {
                    "title": title, "short_title": short_title, "protocol_id": protocol_id,
                    "version": "1.0", "version_date": str(date.today()), "sponsor": sponsor,
                    "phase": phase, "study_type": study_type,
                    "therapeutic_area": therapeutic_area, "indication": indication,
                }
                next_step()
                st.rerun()


# ── Step 1: Scientific Rationale ─────────────────────────────────────────────

def step_rationale():
    st.header("2. Scientific Rationale")
    st.caption("Provide the scientific background and justification for this study.")

    d = st.session_state.study_data.get("rationale", {})

    with st.form("rationale_form"):
        disease_background = st.text_area("Disease Background *", value=d.get("disease_background", ""),
                                           height=120, help="Describe the disease/condition under study")
        current_treatment = st.text_area("Current Treatment Landscape", value=d.get("current_treatment", ""),
                                          height=80)
        unmet_need = st.text_area("Unmet Medical Need", value=d.get("unmet_need", ""), height=80)
        mechanism_of_action = st.text_area("Mechanism of Action *", value=d.get("mechanism_of_action", ""),
                                            height=80, help="How the study intervention works")
        prior_studies = st.text_area("Prior Studies Summary", value=d.get("prior_studies_summary", ""),
                                     height=80)
        study_rationale = st.text_area("Study Rationale *", value=d.get("study_rationale", ""),
                                       height=120, help="Why this study needs to be conducted")

        submitted = st.form_submit_button("Save & Continue", type="primary", use_container_width=True)
        if submitted:
            if not disease_background or not mechanism_of_action or not study_rationale:
                st.error("Please fill in all required fields (*).")
            else:
                st.session_state.study_data["rationale"] = {
                    "disease_background": disease_background,
                    "current_treatment": current_treatment, "unmet_need": unmet_need,
                    "mechanism_of_action": mechanism_of_action,
                    "prior_studies_summary": prior_studies,
                    "study_rationale": study_rationale,
                }
                next_step()
                st.rerun()

    nav_buttons()


# ── Step 2: Objectives & Endpoints ───────────────────────────────────────────

def step_objectives():
    st.header("3. Objectives & Endpoints")
    st.caption("Define what the study aims to achieve and how outcomes will be measured.")

    d = st.session_state.study_data.get("objectives_and_endpoints", {})
    existing_objs = d.get("objectives", [])
    existing_eps = d.get("endpoints", [])

    if "objectives_list" not in st.session_state:
        st.session_state.objectives_list = existing_objs if existing_objs else [{"type": "Primary", "description": ""}]
    if "endpoints_list" not in st.session_state:
        st.session_state.endpoints_list = existing_eps if existing_eps else [{"type": "Primary", "description": "", "measurement": "", "timepoint": ""}]

    st.subheader("Objectives")
    for i, obj in enumerate(st.session_state.objectives_list):
        col1, col2, col3 = st.columns([2, 6, 1])
        with col1:
            st.session_state.objectives_list[i]["type"] = st.selectbox(
                "Type", ["Primary", "Secondary", "Exploratory"], key=f"obj_type_{i}",
                index=["Primary", "Secondary", "Exploratory"].index(obj.get("type", "Primary")))
        with col2:
            st.session_state.objectives_list[i]["description"] = st.text_input(
                "Description *", value=obj.get("description", ""), key=f"obj_desc_{i}")
        with col3:
            if i > 0:
                if st.button("🗑️", key=f"del_obj_{i}"):
                    st.session_state.objectives_list.pop(i)
                    st.rerun()

    if st.button("+ Add Objective"):
        st.session_state.objectives_list.append({"type": "Secondary", "description": ""})
        st.rerun()

    st.divider()
    st.subheader("Endpoints")
    for i, ep in enumerate(st.session_state.endpoints_list):
        col1, col2 = st.columns([2, 6])
        with col1:
            st.session_state.endpoints_list[i]["type"] = st.selectbox(
                "Type", ["Primary", "Secondary", "Exploratory", "Safety"], key=f"ep_type_{i}",
                index=["Primary", "Secondary", "Exploratory", "Safety"].index(ep.get("type", "Primary")))
        with col2:
            st.session_state.endpoints_list[i]["description"] = st.text_input(
                "Description *", value=ep.get("description", ""), key=f"ep_desc_{i}")
        col3, col4, col5 = st.columns([4, 4, 1])
        with col3:
            st.session_state.endpoints_list[i]["measurement"] = st.text_input(
                "Measurement Method", value=ep.get("measurement", ""), key=f"ep_meas_{i}")
        with col4:
            st.session_state.endpoints_list[i]["timepoint"] = st.text_input(
                "Timepoint", value=ep.get("timepoint", ""), key=f"ep_tp_{i}")
        with col5:
            if i > 0:
                if st.button("🗑️", key=f"del_ep_{i}"):
                    st.session_state.endpoints_list.pop(i)
                    st.rerun()

    if st.button("+ Add Endpoint"):
        st.session_state.endpoints_list.append({"type": "Secondary", "description": "", "measurement": "", "timepoint": ""})
        st.rerun()

    st.divider()
    if st.button("Save & Continue", type="primary", use_container_width=True):
        valid_objs = [o for o in st.session_state.objectives_list if o["description"].strip()]
        valid_eps = [e for e in st.session_state.endpoints_list if e["description"].strip()]
        if not valid_objs or not valid_eps:
            st.error("At least one objective and one endpoint are required.")
        else:
            st.session_state.study_data["objectives_and_endpoints"] = {
                "objectives": valid_objs, "endpoints": valid_eps,
            }
            next_step()
            st.rerun()

    nav_buttons()


# ── Step 3: Study Design ─────────────────────────────────────────────────────

def step_design():
    st.header("4. Study Design")
    st.caption("Define the overall study design, randomization, blinding, and duration.")

    d = st.session_state.study_data.get("design", {})

    with st.form("design_form"):
        col1, col2 = st.columns(2)
        with col1:
            rand_options = ["None", "Simple", "Block", "Stratified", "Adaptive"]
            randomization = st.selectbox("Randomization *", rand_options,
                                          index=rand_options.index(d.get("randomization", "None")))
            blind_options = ["Open-label", "Single-blind", "Double-blind", "Triple-blind"]
            blinding = st.selectbox("Blinding *", blind_options,
                                     index=blind_options.index(d.get("blinding", "Open-label")))
            alloc_options = ["", "1:1", "2:1", "3:1", "Other"]
            allocation = st.selectbox("Allocation Ratio", alloc_options)
            n_arms = st.number_input("Number of Arms *", min_value=1, max_value=10,
                                      value=d.get("number_of_arms", 2))
        with col2:
            study_duration = st.number_input("Study Duration *", min_value=1,
                                              value=d.get("study_duration", 24))
            dur_unit = st.selectbox("Duration Unit", ["Days", "Weeks", "Months", "Years"],
                                    index=2)
            treatment_duration = st.number_input("Treatment Duration", min_value=0,
                                                  value=d.get("treatment_duration", 0))
            treat_dur_unit = st.selectbox("Treatment Duration Unit", ["", "Days", "Weeks", "Months", "Years"])
            follow_up = st.number_input("Follow-up Duration", min_value=0,
                                         value=d.get("follow_up_duration", 0))
            fu_unit = st.selectbox("Follow-up Unit", ["", "Days", "Weeks", "Months", "Years"])

        adaptive = st.checkbox("Adaptive Design", value=d.get("adaptive_design", False))
        adaptive_details = ""
        if adaptive:
            adaptive_details = st.text_area("Adaptive Design Details", value=d.get("adaptive_design_details", ""))

        submitted = st.form_submit_button("Save & Continue", type="primary", use_container_width=True)
        if submitted:
            st.session_state.study_data["design"] = {
                "randomization": randomization, "blinding": blinding,
                "allocation_ratio": allocation if allocation else None,
                "number_of_arms": n_arms,
                "study_duration": study_duration, "duration_unit": dur_unit,
                "treatment_duration": treatment_duration if treatment_duration > 0 else None,
                "treatment_duration_unit": treat_dur_unit if treat_dur_unit else None,
                "follow_up_duration": follow_up if follow_up > 0 else None,
                "follow_up_duration_unit": fu_unit if fu_unit else None,
                "adaptive_design": adaptive,
                "adaptive_design_details": adaptive_details if adaptive else None,
                "arms": [],  # simplified for MVP
            }
            next_step()
            st.rerun()

    nav_buttons()


# ── Step 4: Study Population ─────────────────────────────────────────────────

def step_population():
    st.header("5. Study Population")
    st.caption("Define the target population and eligibility criteria.")

    d = st.session_state.study_data.get("population", {})

    if "criteria_list" not in st.session_state:
        existing = d.get("criteria", [])
        st.session_state.criteria_list = existing if existing else [{"type": "Inclusion", "description": "", "category": ""}]

    with st.form("population_form"):
        target_desc = st.text_area("Target Population Description *",
                                    value=d.get("target_population_description", ""), height=80)
        col1, col2, col3 = st.columns(3)
        with col1:
            min_age = st.number_input("Minimum Age", min_value=0, max_value=120,
                                       value=d.get("min_age", 18))
        with col2:
            max_age = st.number_input("Maximum Age", min_value=0, max_value=120,
                                       value=d.get("max_age", 80))
        with col3:
            sex = st.selectbox("Sex", ["All", "Male", "Female"],
                                index=["All", "Male", "Female"].index(d.get("sex", "All")))

        sample_size = st.number_input("Target Sample Size *", min_value=1,
                                       value=d.get("target_sample_size", 100))

        submitted = st.form_submit_button("Save Population Info", type="secondary")
        if submitted:
            st.session_state.study_data.setdefault("population", {}).update({
                "target_population_description": target_desc,
                "min_age": min_age, "max_age": max_age, "sex": sex,
                "target_sample_size": sample_size,
            })

    st.subheader("Eligibility Criteria")
    for i, crit in enumerate(st.session_state.criteria_list):
        col1, col2, col3, col4 = st.columns([2, 5, 2, 1])
        with col1:
            st.session_state.criteria_list[i]["type"] = st.selectbox(
                "Type", ["Inclusion", "Exclusion"], key=f"crit_type_{i}",
                index=["Inclusion", "Exclusion"].index(crit.get("type", "Inclusion")))
        with col2:
            st.session_state.criteria_list[i]["description"] = st.text_input(
                "Criterion *", value=crit.get("description", ""), key=f"crit_desc_{i}")
        with col3:
            st.session_state.criteria_list[i]["category"] = st.text_input(
                "Category", value=crit.get("category", ""), key=f"crit_cat_{i}",
                placeholder="e.g., Age, Lab")
        with col4:
            if i > 0:
                if st.button("🗑️", key=f"del_crit_{i}"):
                    st.session_state.criteria_list.pop(i)
                    st.rerun()

    if st.button("+ Add Criterion"):
        st.session_state.criteria_list.append({"type": "Inclusion", "description": "", "category": ""})
        st.rerun()

    st.divider()
    if st.button("Save & Continue", type="primary", use_container_width=True):
        valid_crits = [c for c in st.session_state.criteria_list if c["description"].strip()]
        if not target_desc or not valid_crits:
            st.error("Population description and at least one criterion are required.")
        else:
            st.session_state.study_data["population"] = {
                "target_population_description": st.session_state.study_data.get("population", {}).get("target_population_description", target_desc),
                "min_age": st.session_state.study_data.get("population", {}).get("min_age", 18),
                "max_age": st.session_state.study_data.get("population", {}).get("max_age", 80),
                "sex": st.session_state.study_data.get("population", {}).get("sex", "All"),
                "target_sample_size": st.session_state.study_data.get("population", {}).get("target_sample_size", 100),
                "criteria": valid_crits,
            }
            next_step()
            st.rerun()

    nav_buttons()


# ── Step 5: Interventions ────────────────────────────────────────────────────

def step_interventions():
    st.header("6. Study Interventions")
    st.caption("Describe the study intervention(s).")

    existing = st.session_state.study_data.get("interventions", [])
    if "interventions_list" not in st.session_state:
        st.session_state.interventions_list = existing if existing else [
            {"name": "", "type": "Drug", "description": "", "dose": "", "route": "Oral", "frequency": "", "duration": ""}
        ]

    for i, intv in enumerate(st.session_state.interventions_list):
        with st.expander(f"Intervention {i + 1}: {intv.get('name', 'New')}", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                st.session_state.interventions_list[i]["name"] = st.text_input(
                    "Name *", value=intv.get("name", ""), key=f"intv_name_{i}")
                type_options = ["Drug", "Biologic", "Device", "Procedure", "Dietary Supplement", "Other"]
                st.session_state.interventions_list[i]["type"] = st.selectbox(
                    "Type *", type_options, key=f"intv_type_{i}",
                    index=type_options.index(intv.get("type", "Drug")))
                st.session_state.interventions_list[i]["dose"] = st.text_input(
                    "Dose", value=intv.get("dose", ""), key=f"intv_dose_{i}",
                    placeholder="e.g., 100 mg")
            with col2:
                route_options = ["Oral", "Intravenous", "Subcutaneous", "Intramuscular",
                                 "Topical", "Inhalation", "Intrathecal", "Other"]
                st.session_state.interventions_list[i]["route"] = st.selectbox(
                    "Route", route_options, key=f"intv_route_{i}",
                    index=route_options.index(intv.get("route", "Oral")))
                st.session_state.interventions_list[i]["frequency"] = st.text_input(
                    "Frequency", value=intv.get("frequency", ""), key=f"intv_freq_{i}",
                    placeholder="e.g., Once daily")
                st.session_state.interventions_list[i]["duration"] = st.text_input(
                    "Duration", value=intv.get("duration", ""), key=f"intv_dur_{i}",
                    placeholder="e.g., 12 weeks")
            st.session_state.interventions_list[i]["description"] = st.text_area(
                "Description", value=intv.get("description", ""), key=f"intv_desc_{i}", height=60)

            if i > 0 and st.button("Remove Intervention", key=f"del_intv_{i}"):
                st.session_state.interventions_list.pop(i)
                st.rerun()

    if st.button("+ Add Intervention"):
        st.session_state.interventions_list.append(
            {"name": "", "type": "Drug", "description": "", "dose": "", "route": "Oral", "frequency": "", "duration": ""})
        st.rerun()

    st.divider()
    if st.button("Save & Continue", type="primary", use_container_width=True):
        valid = [v for v in st.session_state.interventions_list if v.get("name", "").strip()]
        if not valid:
            st.error("At least one intervention with a name is required.")
        else:
            st.session_state.study_data["interventions"] = valid
            next_step()
            st.rerun()

    nav_buttons()


# ── Step 6: Statistical Considerations ───────────────────────────────────────

def step_statistics():
    st.header("7. Statistical Considerations")
    st.caption("Define the statistical analysis plan.")

    d = st.session_state.study_data.get("statistical_considerations", {})

    with st.form("stats_form"):
        sample_justification = st.text_area("Sample Size Justification *",
                                             value=d.get("sample_size_justification", ""), height=100)
        primary_method = st.text_input("Primary Analysis Method *",
                                        value=d.get("primary_analysis_method", ""),
                                        placeholder="e.g., ANCOVA with baseline as covariate")
        col1, col2 = st.columns(2)
        with col1:
            sig_level = st.number_input("Significance Level (alpha)", value=d.get("significance_level", 0.05),
                                         min_value=0.001, max_value=0.5, step=0.01, format="%.3f")
        with col2:
            power = st.number_input("Statistical Power", value=d.get("power", 0.80),
                                     min_value=0.5, max_value=1.0, step=0.05, format="%.2f")

        interim = st.checkbox("Interim Analysis Planned", value=d.get("interim_analysis", False))
        interim_details = ""
        if interim:
            interim_details = st.text_area("Interim Analysis Details", value=d.get("interim_analysis_details", ""))

        missing_data = st.text_input("Missing Data Handling", value=d.get("missing_data_handling", ""),
                                      placeholder="e.g., Multiple imputation")

        submitted = st.form_submit_button("Save & Continue", type="primary", use_container_width=True)
        if submitted:
            if not sample_justification or not primary_method:
                st.error("Sample size justification and primary analysis method are required.")
            else:
                st.session_state.study_data["statistical_considerations"] = {
                    "sample_size_justification": sample_justification,
                    "primary_analysis_method": primary_method,
                    "significance_level": sig_level, "power": power,
                    "interim_analysis": interim,
                    "interim_analysis_details": interim_details if interim else None,
                    "missing_data_handling": missing_data if missing_data else None,
                }
                next_step()
                st.rerun()

    nav_buttons()


# ── Step 7: Safety Monitoring ────────────────────────────────────────────────

def step_safety():
    st.header("8. Safety Monitoring")
    st.caption("Define safety reporting and monitoring plans.")

    d = st.session_state.study_data.get("safety", {})

    with st.form("safety_form"):
        ae_reporting = st.text_area("Adverse Event Reporting *",
                                     value=d.get("adverse_event_reporting",
                                                 "Standard adverse event reporting per ICH E6(R2) guidelines."),
                                     height=100)
        sae_process = st.text_area("SAE Reporting Process", value=d.get("serious_adverse_event_process", ""),
                                    height=80)
        dsmb = st.checkbox("Data Safety Monitoring Board (DSMB)",
                            value=d.get("data_safety_monitoring_board", False))
        dsmb_details = ""
        if dsmb:
            dsmb_details = st.text_area("DSMB Details", value=d.get("dsmb_details", ""))
        stopping_rules = st.text_area("Stopping Rules", value=d.get("stopping_rules", ""), height=80)

        submitted = st.form_submit_button("Save & Continue", type="primary", use_container_width=True)
        if submitted:
            st.session_state.study_data["safety"] = {
                "adverse_event_reporting": ae_reporting,
                "serious_adverse_event_process": sae_process if sae_process else None,
                "data_safety_monitoring_board": dsmb,
                "dsmb_details": dsmb_details if dsmb else None,
                "stopping_rules": stopping_rules if stopping_rules else None,
            }
            next_step()
            st.rerun()

    nav_buttons()


# ── Step 8: Review & Generate ────────────────────────────────────────────────

def step_review():
    st.header("9. Review & Generate Protocol")

    sd = st.session_state.study_data

    # Summary
    if sd.get("identification"):
        ident = sd["identification"]
        st.subheader("Study Summary")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Title:** {ident.get('title', 'N/A')}")
            st.markdown(f"**Protocol ID:** {ident.get('protocol_id', 'N/A')}")
            st.markdown(f"**Phase:** {ident.get('phase', 'N/A')}")
        with col2:
            st.markdown(f"**Sponsor:** {ident.get('sponsor', 'N/A')}")
            st.markdown(f"**Indication:** {ident.get('indication', 'N/A')}")
            st.markdown(f"**Therapeutic Area:** {ident.get('therapeutic_area', 'N/A')}")

    st.divider()

    # Completeness check
    required = ["identification", "rationale", "objectives_and_endpoints", "design",
                 "population", "interventions", "statistical_considerations", "safety"]
    missing = [r for r in required if r not in sd or not sd[r]]
    if missing:
        st.warning(f"Missing sections: {', '.join(missing)}. Go back and fill them in.")

    # Actions
    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("🔍 Validate (SPIRIT)", type="secondary", use_container_width=True):
            payload = _build_payload(sd)
            if payload:
                try:
                    resp = requests.post(f"{API_BASE}/studies/validate", json=payload, timeout=30)
                    if resp.status_code == 200:
                        st.session_state.validation_report = resp.json()
                    else:
                        st.error(f"Validation failed: {resp.text}")
                except requests.ConnectionError:
                    st.error("Cannot reach the API. Ensure the backend is running.")

    with col2:
        if st.button("📄 Generate Protocol", type="primary", use_container_width=True):
            payload = _build_payload(sd)
            if payload:
                try:
                    resp = requests.post(f"{API_BASE}/protocol/generate-from-input", json=payload, timeout=60)
                    if resp.status_code == 200:
                        st.session_state.generated_protocol = resp.json()
                    else:
                        st.error(f"Generation failed: {resp.text}")
                except requests.ConnectionError:
                    st.error("Cannot reach the API. Ensure the backend is running.")

    with col3:
        if st.button("📥 Export Word Document", type="secondary", use_container_width=True):
            payload = _build_payload(sd)
            if payload:
                try:
                    resp = requests.post(f"{API_BASE}/protocol/export-from-input", json=payload, timeout=60)
                    if resp.status_code == 200:
                        st.download_button(
                            "⬇️ Download .docx",
                            data=resp.content,
                            file_name=f"{sd.get('identification', {}).get('protocol_id', 'protocol')}.docx",
                            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        )
                    else:
                        st.error(f"Export failed: {resp.text}")
                except requests.ConnectionError:
                    st.error("Cannot reach the API. Ensure the backend is running.")

    # Validation report
    if st.session_state.validation_report:
        vr = st.session_state.validation_report
        st.divider()
        st.subheader("SPIRIT Validation Report")

        metric_cols = st.columns(4)
        metric_cols[0].metric("Score", f"{vr['score']}%")
        metric_cols[1].metric("Passed", vr["passed"])
        metric_cols[2].metric("Failed", vr["failed"])
        metric_cols[3].metric("Warnings", vr["warnings"])

        for item in vr["items"]:
            icon = {"Pass": "✅", "Fail": "❌", "Warning": "⚠️", "N/A": "➖"}.get(item["status"], "❓")
            st.markdown(f"{icon} **[{item['item_number']}]** {item['description']} — _{item['message']}_")

    # Generated protocol preview
    if st.session_state.generated_protocol:
        st.divider()
        st.subheader("Generated Protocol Preview")

        protocol = st.session_state.generated_protocol
        for section in protocol.get("sections", []):
            with st.expander(f"Section {section['number']}: {section['title']}"):
                st.text(section["content"])
                for sub in section.get("subsections", []):
                    st.markdown(f"**{sub['number']} {sub['title']}**")
                    st.text(sub["content"])

    nav_buttons()


# ── Payload Builder ───────────────────────────────────────────────────────────

def _build_payload(sd: dict) -> dict | None:
    """Build the API payload from session state."""
    required = ["identification", "rationale", "objectives_and_endpoints", "design",
                 "population", "interventions", "statistical_considerations", "safety"]
    missing = [r for r in required if r not in sd or not sd[r]]
    if missing:
        st.error(f"Cannot proceed — missing: {', '.join(missing)}")
        return None

    return sd


# ── Router ────────────────────────────────────────────────────────────────────

STEP_HANDLERS = [
    step_identification,
    step_rationale,
    step_objectives,
    step_design,
    step_population,
    step_interventions,
    step_statistics,
    step_safety,
    step_review,
]

# Main title
st.title("Clinical Protocol Generation Tool")
st.caption("ICH M11 compliant · SPIRIT validated · USDM graph model")
st.divider()

# Render current step
STEP_HANDLERS[st.session_state.step]()
