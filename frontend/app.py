"""Streamlit frontend for the Clinical Protocol Generation Tool.

Provides a guided multi-step form for entering study data, validating
against SPIRIT checklist, generating protocols, and exporting to Word.
"""

import base64
import json
import os
from datetime import date
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

API_BASE = os.environ.get("API_BASE", "http://localhost:8000/api/v1")

# ── Page Config ───────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Clinical Protocol Generator",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom Theme CSS ──────────────────────────────────────────────────────────

THEME_CSS = """
<style>
/* === Color Palette === */
:root {
    --primary: #1B4F72;
    --primary-light: #2980B9;
    --accent: #16A085;
    --accent-light: #1ABC9C;
    --warning: #E67E22;
    --danger: #E74C3C;
    --success: #27AE60;
    --bg-dark: #1C2833;
    --bg-card: #F8F9FA;
    --text-muted: #7F8C8D;
}

/* === Sidebar === */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #1C2833 0%, #2C3E50 100%);
}
[data-testid="stSidebar"] * {
    color: #ECF0F1 !important;
}
[data-testid="stSidebar"] .stButton > button {
    background: transparent !important;
    border: 1px solid rgba(255,255,255,0.15) !important;
    color: #ECF0F1 !important;
    border-radius: 8px !important;
    transition: all 0.2s ease !important;
    font-weight: 500 !important;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background: rgba(255,255,255,0.1) !important;
    border-color: #1ABC9C !important;
}
[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #1ABC9C, #16A085) !important;
    border: none !important;
    color: #fff !important;
    font-weight: 600 !important;
}

/* === Header gradient bar === */
.main-header {
    background: linear-gradient(135deg, #1B4F72, #2980B9, #1ABC9C);
    padding: 1.5rem 2rem;
    border-radius: 12px;
    margin-bottom: 1.5rem;
    color: white;
}
.main-header h1 { color: white; margin: 0; font-size: 1.6rem; }
.main-header p { color: rgba(255,255,255,0.85); margin: 0.3rem 0 0 0; font-size: 0.9rem; }

/* === Cards === */
.metric-card {
    background: linear-gradient(135deg, #fff, #F8F9FA);
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    border-left: 4px solid #1B4F72;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    margin-bottom: 1rem;
}
.metric-card.accent { border-left-color: #1ABC9C; }
.metric-card.warning { border-left-color: #E67E22; }
.metric-card.danger { border-left-color: #E74C3C; }
.metric-card.success { border-left-color: #27AE60; }
.metric-card h3 { margin: 0; font-size: 1.8rem; color: #1B4F72; }
.metric-card p { margin: 0.2rem 0 0 0; color: #7F8C8D; font-size: 0.85rem; }

/* === Notification badge === */
.notif-badge {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: #E74C3C;
    color: #fff !important;
    border-radius: 50%;
    width: 22px;
    height: 22px;
    font-size: 0.75rem;
    font-weight: 700;
    margin-left: 6px;
    vertical-align: middle;
}

/* === Review status pills === */
.review-pill {
    display: inline-block;
    padding: 3px 12px;
    border-radius: 20px;
    font-size: 0.8rem;
    font-weight: 600;
    text-transform: uppercase;
}
.review-pill.pending { background: #FEF3E2; color: #E67E22; }
.review-pill.approved { background: #E8F8F0; color: #27AE60; }
.review-pill.rejected { background: #FDEDEC; color: #E74C3C; }

/* === Step progress bar === */
.step-progress {
    display: flex;
    gap: 4px;
    margin-bottom: 0.5rem;
}
.step-dot {
    height: 4px;
    flex: 1;
    border-radius: 2px;
    background: rgba(255,255,255,0.2);
}
.step-dot.done { background: #1ABC9C; }
.step-dot.active { background: #E67E22; }

/* === Section header === */
.section-header {
    background: linear-gradient(135deg, #F8F9FA, #EBF5FB);
    border-radius: 10px;
    padding: 1rem 1.4rem;
    margin-bottom: 1rem;
    border-left: 4px solid #2980B9;
}
.section-header h2 { margin: 0; color: #1B4F72; font-size: 1.3rem; }
.section-header p { margin: 0.3rem 0 0 0; color: #5D6D7E; font-size: 0.85rem; }

/* === Study card === */
.study-card {
    background: #fff;
    border: 1px solid #E5E8EB;
    border-radius: 12px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 0.8rem;
    transition: box-shadow 0.2s ease, border-color 0.2s ease;
}
.study-card:hover {
    box-shadow: 0 4px 16px rgba(0,0,0,0.08);
    border-color: #2980B9;
}

/* === Main area buttons === */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #1B4F72, #2980B9) !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}
.stButton > button[kind="secondary"] {
    border-color: #2980B9 !important;
    color: #1B4F72 !important;
    border-radius: 8px !important;
}

/* === Login === */
.login-box {
    max-width: 440px;
    margin: 5rem auto;
    background: #fff;
    border-radius: 16px;
    padding: 2.5rem;
    box-shadow: 0 8px 32px rgba(0,0,0,0.1);
    border-top: 4px solid #1B4F72;
}

/* === Expander  === */
.streamlit-expanderHeader {
    font-weight: 600 !important;
    color: #1B4F72 !important;
}

/* === Divider color === */
hr { border-color: #E5E8EB !important; }
</style>
"""

st.markdown(THEME_CSS, unsafe_allow_html=True)

# ── Session State Init ────────────────────────────────────────────────────────

STEPS = [
    "Study Identification",
    "Scientific Rationale",
    "Objectives & Endpoints",
    "Study Design",
    "Study Schedule (USDM)",
    "Study Population",
    "Interventions",
    "Statistical Considerations",
    "Safety Monitoring",
    "Review & Generate",
]

SECTION_KEYS = [
    "identification", "rationale", "objectives_and_endpoints", "design",
    "design", "population", "interventions", "statistical_considerations",
    "safety", "review",
]

defaults = {
    "step": 0,
    "study_data": {},
    "generated_protocol": None,
    "validation_report": None,
    "pdf_bytes": None,
    "word_bytes": None,
    "active_output": None,
    "usdm_json": None,
    "auth_token": None,
    "auth_role": None,
    "auth_name": None,
    "auth_email": None,
    "page": "protocol",
    "notif_count": 0,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ── Auth Helpers ──────────────────────────────────────────────────────────────

def is_logged_in() -> bool:
    return st.session_state.auth_token is not None

def has_role(*roles) -> bool:
    return st.session_state.auth_role in roles

def auth_headers() -> dict:
    return {"Authorization": f"Bearer {st.session_state.auth_token}"}

def do_logout():
    for k in ["auth_token", "auth_role", "auth_name", "auth_email"]:
        st.session_state[k] = None

def _fetch_notif_count():
    """Fetch notification count for the current user."""
    if not is_logged_in():
        return 0
    try:
        resp = requests.get(f"{API_BASE}/reviews/notifications/count",
                            headers=auth_headers(), timeout=5)
        if resp.status_code == 200:
            return resp.json().get("count", 0)
    except Exception:
        pass
    return 0


# ── Login Page ────────────────────────────────────────────────────────────────

def show_login():
    st.markdown("""
    <div style="text-align:center; margin-top:3rem; margin-bottom:1rem;">
        <h1 style="color:#1B4F72; font-size:2.2rem;">🧬 Clinical Protocol Generator</h1>
        <p style="color:#7F8C8D; font-size:1rem;">ICH M11 · SPIRIT · USDM Compliant</p>
    </div>
    """, unsafe_allow_html=True)

    col_l, col_m, col_r = st.columns([1, 2, 1])
    with col_m:
        with st.form("login_form"):
            st.markdown("#### Sign In")
            email = st.text_input("Email", placeholder="admin@protocol.local")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In", type="primary", width="stretch")
            if submitted:
                try:
                    resp = requests.post(f"{API_BASE}/auth/login",
                                         json={"email": email, "password": password}, timeout=10)
                    if resp.status_code == 200:
                        data = resp.json()
                        st.session_state.auth_token = data["access_token"]
                        st.session_state.auth_role = data["role"]
                        st.session_state.auth_name = data["full_name"]
                        st.session_state.auth_email = email
                        st.rerun()
                    else:
                        st.error("Invalid email or password")
                except requests.ConnectionError:
                    st.error("Cannot reach the API. Ensure the backend is running.")
        st.caption("Default: admin@protocol.local / admin123")


# ── Demo Data ─────────────────────────────────────────────────────────────────

def _demo_data() -> dict:
    """Return a complete sample study dataset for testing."""
    return {
        "identification": {
            "title": (
                "A Randomized, Double-Blind, Placebo-Controlled Phase III Study to Evaluate "
                "the Efficacy and Safety of Vemurafenib in Patients with Previously Untreated "
                "BRAF V600E Mutation-Positive Non-Small Cell Lung Cancer"
            ),
            "short_title": "BEACON-LUNG",
            "protocol_id": "NOVA-VMB-301",
            "version": "1.0",
            "version_date": str(date.today()),
            "sponsor": "NovaCure Therapeutics Inc.",
            "phase": "Phase III",
            "study_type": "Interventional",
            "therapeutic_area": "Oncology",
            "indication": "Non-Small Cell Lung Cancer (NSCLC)",
        },
        "rationale": {
            "disease_background": (
                "Non-small cell lung cancer (NSCLC) accounts for approximately 85% of all lung "
                "cancers and remains the leading cause of cancer-related mortality worldwide. "
                "BRAF V600E mutations are found in approximately 2-4% of NSCLC patients and are "
                "associated with aggressive disease and poor prognosis."
            ),
            "current_treatment": (
                "Current first-line treatment for advanced NSCLC includes platinum-based "
                "chemotherapy and immune checkpoint inhibitors. For BRAF-mutant NSCLC, "
                "dabrafenib plus trametinib is the only approved targeted therapy, but "
                "responses are limited in duration."
            ),
            "unmet_need": (
                "There is a significant unmet need for more effective and durable targeted "
                "therapies for BRAF V600E-mutant NSCLC, as current options provide limited "
                "progression-free survival."
            ),
            "mechanism_of_action": (
                "Vemurafenib is a potent, selective inhibitor of the BRAF V600E kinase that "
                "blocks the RAF/MEK/ERK signaling pathway, inhibiting tumor cell proliferation "
                "and inducing apoptosis in BRAF V600E-mutant cells."
            ),
            "prior_studies_summary": (
                "Phase I/II data (Study NOVA-VMB-101) demonstrated a confirmed objective "
                "response rate of 42% and median PFS of 7.3 months in 68 evaluable BRAF "
                "V600E-positive NSCLC patients, with a manageable safety profile."
            ),
            "study_rationale": (
                "Based on encouraging Phase II efficacy and favorable risk-benefit data, a "
                "confirmatory Phase III trial is warranted to evaluate vemurafenib versus "
                "placebo as first-line treatment in BRAF V600E-positive NSCLC patients."
            ),
        },
        "objectives_and_endpoints": {
            "objectives": [
                {"type": "Primary", "description": "To evaluate the efficacy of vemurafenib vs placebo in terms of progression-free survival (PFS)"},
                {"type": "Secondary", "description": "To assess overall survival (OS) in the vemurafenib vs placebo arms"},
                {"type": "Secondary", "description": "To evaluate objective response rate (ORR) per RECIST v1.1"},
                {"type": "Exploratory", "description": "To identify predictive biomarkers associated with treatment response"},
            ],
            "endpoints": [
                {"type": "Primary", "description": "Progression-Free Survival (PFS)", "measurement": "RECIST v1.1 by BICR", "timepoint": "From randomization to progression or death"},
                {"type": "Secondary", "description": "Overall Survival (OS)", "measurement": "Time to death from any cause", "timepoint": "Up to 36 months"},
                {"type": "Secondary", "description": "Objective Response Rate (ORR)", "measurement": "RECIST v1.1 by investigator", "timepoint": "At Week 8, then every 8 weeks"},
                {"type": "Safety", "description": "Incidence of treatment-emergent adverse events", "measurement": "CTCAE v5.0", "timepoint": "Continuous through 30 days post-treatment"},
            ],
        },
        "design": {
            "randomization": "Stratified",
            "blinding": "Double-blind",
            "allocation_ratio": "2:1",
            "number_of_arms": 2,
            "study_duration": 36,
            "duration_unit": "Months",
            "treatment_duration": 12,
            "treatment_duration_unit": "Months",
            "follow_up_duration": 24,
            "follow_up_duration_unit": "Months",
            "adaptive_design": False,
            "adaptive_design_details": None,
            "arms": [
                {"name": "Vemurafenib", "type": "Experimental", "description": "Vemurafenib 960 mg BID", "size": 300},
                {"name": "Placebo", "type": "Placebo Comparator", "description": "Matching placebo BID", "size": 150},
            ],
            "epochs": [
                {
                    "name": "Screening",
                    "type": "Screening",
                    "order": 1,
                    "duration": 4,
                    "duration_unit": "Weeks",
                    "description": "Eligibility assessment and baseline evaluations",
                    "encounters": [
                        {
                            "name": "Screening Visit",
                            "visit_window": "Day -28 to Day -1",
                            "activities": [
                                {"name": "Informed Consent", "type": "Informed Consent", "is_conditional": False},
                                {"name": "Medical History", "type": "Data Collection", "is_conditional": False},
                                {"name": "Physical Examination", "type": "Physical Examination", "is_conditional": False},
                                {"name": "Vital Signs", "type": "Vital Signs", "is_conditional": False},
                                {"name": "12-lead ECG", "type": "ECG", "is_conditional": False},
                                {"name": "Hematology, Chemistry, Urinalysis", "type": "Laboratory", "is_conditional": False},
                                {"name": "CT/MRI Tumor Assessment", "type": "Imaging", "is_conditional": False},
                                {"name": "BRAF V600E Confirmation", "type": "Laboratory", "is_conditional": False},
                                {"name": "Pregnancy Test", "type": "Laboratory", "is_conditional": True},
                            ],
                        },
                    ],
                },
                {
                    "name": "Treatment",
                    "type": "Treatment",
                    "order": 2,
                    "duration": 12,
                    "duration_unit": "Months",
                    "description": "Active treatment period with 28-day cycles",
                    "encounters": [
                        {
                            "name": "Cycle 1 Day 1 (Baseline)",
                            "visit_window": "Day 1",
                            "activities": [
                                {"name": "Randomization", "type": "Randomization", "is_conditional": False},
                                {"name": "Physical Examination", "type": "Physical Examination", "is_conditional": False},
                                {"name": "Vital Signs", "type": "Vital Signs", "is_conditional": False},
                                {"name": "Hematology & Chemistry", "type": "Laboratory", "is_conditional": False},
                                {"name": "Study Drug Dispensing", "type": "Drug Administration", "is_conditional": False},
                                {"name": "AE Assessment", "type": "Assessment", "is_conditional": False},
                            ],
                        },
                        {
                            "name": "Cycle 1 Day 15",
                            "visit_window": "\u00b13 days",
                            "activities": [
                                {"name": "Vital Signs", "type": "Vital Signs", "is_conditional": False},
                                {"name": "Hematology", "type": "Laboratory", "is_conditional": False},
                                {"name": "AE Assessment", "type": "Assessment", "is_conditional": False},
                            ],
                        },
                        {
                            "name": "Subsequent Cycles Day 1",
                            "visit_window": "\u00b13 days",
                            "activities": [
                                {"name": "Physical Examination", "type": "Physical Examination", "is_conditional": False},
                                {"name": "Vital Signs", "type": "Vital Signs", "is_conditional": False},
                                {"name": "Hematology & Chemistry", "type": "Laboratory", "is_conditional": False},
                                {"name": "CT/MRI Tumor Assessment", "type": "Imaging", "is_conditional": True},
                                {"name": "Study Drug Dispensing", "type": "Drug Administration", "is_conditional": False},
                                {"name": "AE Assessment", "type": "Assessment", "is_conditional": False},
                            ],
                        },
                    ],
                },
                {
                    "name": "Follow-up",
                    "type": "Follow-up",
                    "order": 3,
                    "duration": 24,
                    "duration_unit": "Months",
                    "description": "Long-term survival follow-up after treatment completion",
                    "encounters": [
                        {
                            "name": "End of Treatment Visit",
                            "visit_window": "Within 7 days of last dose",
                            "activities": [
                                {"name": "Physical Examination", "type": "Physical Examination", "is_conditional": False},
                                {"name": "Vital Signs", "type": "Vital Signs", "is_conditional": False},
                                {"name": "12-lead ECG", "type": "ECG", "is_conditional": False},
                                {"name": "Hematology & Chemistry", "type": "Laboratory", "is_conditional": False},
                                {"name": "CT/MRI Tumor Assessment", "type": "Imaging", "is_conditional": False},
                                {"name": "AE Assessment", "type": "Assessment", "is_conditional": False},
                            ],
                        },
                        {
                            "name": "Safety Follow-up",
                            "visit_window": "30 days post last dose",
                            "activities": [
                                {"name": "AE Assessment", "type": "Assessment", "is_conditional": False},
                                {"name": "Concomitant Medications", "type": "Data Collection", "is_conditional": False},
                            ],
                        },
                        {
                            "name": "Survival Follow-up (q12w)",
                            "visit_window": "Every 12 weeks",
                            "activities": [
                                {"name": "Survival Status", "type": "Data Collection", "is_conditional": False},
                                {"name": "Subsequent Anti-cancer Therapy", "type": "Data Collection", "is_conditional": False},
                            ],
                        },
                    ],
                },
            ],
            "study_cells": [
                {"arm_name": "Vemurafenib", "epoch_name": "Screening", "description": "Standard screening procedures"},
                {"arm_name": "Vemurafenib", "epoch_name": "Treatment", "description": "Vemurafenib 960 mg BID in 28-day cycles"},
                {"arm_name": "Vemurafenib", "epoch_name": "Follow-up", "description": "Survival follow-up every 12 weeks"},
                {"arm_name": "Placebo", "epoch_name": "Screening", "description": "Standard screening procedures"},
                {"arm_name": "Placebo", "epoch_name": "Treatment", "description": "Matching placebo BID in 28-day cycles"},
                {"arm_name": "Placebo", "epoch_name": "Follow-up", "description": "Survival follow-up every 12 weeks"},
            ],
        },
        "population": {
            "target_population_description": (
                "Adult patients with histologically confirmed BRAF V600E mutation-positive "
                "advanced (Stage IIIB/IV) NSCLC who have not received prior systemic therapy"
            ),
            "min_age": 18,
            "max_age": 80,
            "sex": "All",
            "target_sample_size": 450,
            "criteria": [
                {"type": "Inclusion", "description": "Age \u226518 years at screening", "category": "Age"},
                {"type": "Inclusion", "description": "Histologically confirmed NSCLC with documented BRAF V600E mutation", "category": "Diagnosis"},
                {"type": "Inclusion", "description": "ECOG performance status 0 or 1", "category": "Performance"},
                {"type": "Inclusion", "description": "At least one measurable lesion per RECIST v1.1", "category": "Disease"},
                {"type": "Inclusion", "description": "Adequate organ function (ANC \u22651500/\u00b5L, platelets \u2265100,000/\u00b5L, Hb \u22659 g/dL)", "category": "Lab"},
                {"type": "Exclusion", "description": "Prior systemic anti-cancer therapy for advanced NSCLC", "category": "Treatment"},
                {"type": "Exclusion", "description": "Known active brain metastases (treated stable allowed)", "category": "CNS"},
                {"type": "Exclusion", "description": "Pregnant or breastfeeding women", "category": "Reproductive"},
            ],
        },
        "interventions": [
            {
                "name": "Vemurafenib",
                "type": "Drug",
                "description": "Vemurafenib 960 mg tablets administered orally twice daily continuously in 28-day cycles",
                "dose": "960 mg",
                "route": "Oral",
                "frequency": "Twice daily",
                "duration": "12 months or until progression",
            },
            {
                "name": "Placebo",
                "type": "Drug",
                "description": "Matching placebo tablets administered orally twice daily continuously in 28-day cycles",
                "dose": "Matching tablets",
                "route": "Oral",
                "frequency": "Twice daily",
                "duration": "12 months or until progression",
            },
        ],
        "statistical_considerations": {
            "sample_size_justification": (
                "A sample size of 450 patients (300 vemurafenib, 150 placebo) provides 90% "
                "power to detect a hazard ratio of 0.65 for PFS, assuming a median PFS of "
                "4.5 months in the placebo arm, at a two-sided alpha of 0.05, accounting for "
                "a 10% dropout rate."
            ),
            "primary_analysis_method": "Stratified log-rank test with Cox proportional hazards model",
            "significance_level": 0.05,
            "power": 0.90,
            "interim_analysis": True,
            "interim_analysis_details": (
                "One planned interim analysis at 60% of PFS events using the Lan-DeMets "
                "alpha spending function with O'Brien-Fleming boundaries"
            ),
            "missing_data_handling": "Multiple imputation under missing-at-random assumption",
        },
        "safety": {
            "adverse_event_reporting": (
                "All adverse events will be collected from first dose through 30 days after "
                "last dose, graded per CTCAE v5.0. All SAEs will be reported within 24 hours "
                "to the sponsor."
            ),
            "serious_adverse_event_process": (
                "Investigators must report SAEs to the sponsor within 24 hours of awareness. "
                "The sponsor will report SUSARs to regulatory authorities per local requirements."
            ),
            "data_safety_monitoring_board": True,
            "dsmb_details": (
                "An independent DSMB of 3 members (2 oncologists, 1 biostatistician) will "
                "review safety data every 6 months and at the interim analysis."
            ),
            "stopping_rules": (
                "The study may be stopped early for overwhelming efficacy (crossing O'Brien-Fleming "
                "boundary at interim) or futility (conditional power <10%)."
            ),
        },
    }


# ── Sidebar ───────────────────────────────────────────────────────────────────

def show_sidebar():
    # Fetch notification count once per render
    notif_count = _fetch_notif_count()
    st.session_state.notif_count = notif_count

    with st.sidebar:
        st.markdown("### 🧬 Protocol Generator")
        st.caption("ICH M11 · SPIRIT · USDM")
        st.markdown("---")

        # User info card
        role_colors = {
            "admin": "#E74C3C", "medical_writer": "#2980B9",
            "reviewer": "#E67E22", "viewer": "#7F8C8D",
        }
        role_color = role_colors.get(st.session_state.auth_role, "#7F8C8D")
        st.markdown(f"""
        <div style="background:rgba(255,255,255,0.05); border-radius:10px; padding:0.8rem 1rem; margin-bottom:0.8rem;">
            <div style="font-size:1rem; font-weight:600;">👤 {st.session_state.auth_name}</div>
            <div style="margin-top:4px;">
                <span style="background:{role_color}; color:#fff; padding:2px 10px; border-radius:12px;
                             font-size:0.75rem; font-weight:600; text-transform:uppercase;">
                    {st.session_state.auth_role.replace('_', ' ')}
                </span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("🚪 Logout", width="stretch"):
            do_logout()
            st.rerun()

        st.markdown("---")
        st.markdown("**NAVIGATION**")

        # Nav items with icons
        nav_items = [
            ("protocol", "📝", "Protocol Builder"),
            ("upload", "📄", "Upload & Parse"),
            ("dashboard", "📚", "Saved Studies"),
            ("reviews", "🔍", "Reviews"),
        ]
        # Add notification badge to reviews
        for page_key, icon, label in nav_items:
            display_label = f"{icon} {label}"
            if page_key == "reviews" and notif_count > 0:
                display_label = f"{icon} {label} ({notif_count})"
            is_active = st.session_state.page == page_key
            if st.button(display_label, width="stretch",
                         type="primary" if is_active else "secondary",
                         key=f"nav_{page_key}"):
                st.session_state.page = page_key
                st.rerun()

        if has_role("admin"):
            if st.button("👥 User Management", width="stretch",
                         type="primary" if st.session_state.page == "admin" else "secondary"):
                st.session_state.page = "admin"
                st.rerun()

        if st.button("🔀 Compare Protocols", width="stretch",
                     type="primary" if st.session_state.page == "compare" else "secondary"):
            st.session_state.page = "compare"
            st.rerun()

        if st.button("👤 My Profile", width="stretch",
                     type="primary" if st.session_state.page == "profile" else "secondary"):
            st.session_state.page = "profile"
            st.rerun()

        # Notification banner
        if notif_count > 0:
            st.markdown("---")
            st.markdown(f"""
            <div style="background:rgba(231,76,60,0.15); border-radius:10px; padding:0.7rem 1rem;
                        border-left:3px solid #E74C3C;">
                <span style="font-size:0.9rem; font-weight:600;">🔔 {notif_count} pending review{'s' if notif_count != 1 else ''}</span>
            </div>
            """, unsafe_allow_html=True)

        # Step progress (only on protocol page)
        if st.session_state.page == "protocol":
            st.markdown("---")
            st.markdown("**BUILDER STEPS**")

            # Progress bar
            progress_html = '<div class="step-progress">'
            for i in range(len(STEPS)):
                cls = "done" if i < st.session_state.step else ("active" if i == st.session_state.step else "")
                progress_html += f'<div class="step-dot {cls}"></div>'
            progress_html += '</div>'
            st.markdown(progress_html, unsafe_allow_html=True)

            for i, step_name in enumerate(STEPS):
                if i < st.session_state.step:
                    label = f"✅ {step_name}"
                elif i == st.session_state.step:
                    label = f"▶️ **{step_name}**"
                else:
                    label = f"⬜ {step_name}"
                if st.button(label, key=f"nav_{i}", width="stretch"):
                    st.session_state.step = i
                    st.rerun()

            st.markdown("---")

            # Demo data loader
            if has_role("admin", "medical_writer"):
                if st.button("🧪 Load Demo Data", width="stretch",
                             help="Fill all sections with sample oncology study data"):
                    st.session_state.study_data = _demo_data()
                    for key in ["objectives_list", "endpoints_list", "criteria_list",
                                 "interventions_list", "epochs_list", "cells_list"]:
                        st.session_state.pop(key, None)
                    st.session_state.step = len(STEPS) - 1
                    st.rerun()

        st.markdown("---")
        # API status
        _api_root = API_BASE.rsplit("/api", 1)[0]
        try:
            resp = requests.get(f"{_api_root}/health", timeout=3)
            health = resp.json()
            if health.get("database") == "connected":
                st.markdown("""
                <div style="background:rgba(39,174,96,0.15); border-radius:8px; padding:0.5rem 0.8rem; text-align:center;">
                    <span style="color:#27AE60; font-weight:600;">● API & DB Connected</span>
                </div>
                """, unsafe_allow_html=True)
            else:
                st.warning("API up, DB disconnected")
        except Exception:
            st.error("API not reachable")


# ── Saved Studies Dashboard ───────────────────────────────────────────────────

def show_dashboard():
    st.markdown("""
    <div class="main-header">
        <h1>📚 Saved Studies Dashboard</h1>
        <p>Manage, analyze, and load your clinical study protocols</p>
    </div>
    """, unsafe_allow_html=True)

    try:
        resp = requests.get(f"{API_BASE}/studies/", headers=auth_headers(), timeout=10)
        if resp.status_code == 200:
            studies = resp.json()
            if not studies:
                st.info("No studies saved yet. Go to Protocol Builder to create one.")
                return

            # Summary metrics with styled cards
            phases = {}
            for s in studies:
                p = s.get("phase", "Unknown")
                phases[p] = phases.get(p, 0) + 1
            sponsors = set(s.get("sponsor", "") for s in studies)
            latest = studies[0].get("created_at", "")[:10] if studies else "-"

            mc = st.columns(4)
            mc[0].markdown(f'<div class="metric-card"><h3>{len(studies)}</h3><p>Total Studies</p></div>', unsafe_allow_html=True)
            mc[1].markdown(f'<div class="metric-card accent"><h3>{len(phases)}</h3><p>Study Phases</p></div>', unsafe_allow_html=True)
            mc[2].markdown(f'<div class="metric-card warning"><h3>{len(sponsors)}</h3><p>Sponsors</p></div>', unsafe_allow_html=True)
            mc[3].markdown(f'<div class="metric-card success"><h3>{latest}</h3><p>Latest Study</p></div>', unsafe_allow_html=True)

            # ── Analytics Charts ──
            st.divider()
            st.subheader("📊 Analytics")
            chart_c1, chart_c2 = st.columns(2)

            with chart_c1:
                st.markdown("**Studies by Phase**")
                phase_df = pd.DataFrame(
                    [{"Phase": k, "Count": v} for k, v in phases.items()]
                )
                if not phase_df.empty:
                    st.bar_chart(phase_df.set_index("Phase"))

            with chart_c2:
                sponsor_counts = {}
                for s in studies:
                    sp = s.get("sponsor", "Unknown")
                    sponsor_counts[sp] = sponsor_counts.get(sp, 0) + 1
                st.markdown("**Studies by Sponsor**")
                sponsor_df = pd.DataFrame(
                    [{"Sponsor": k, "Count": v} for k, v in sponsor_counts.items()]
                )
                if not sponsor_df.empty:
                    st.bar_chart(sponsor_df.set_index("Sponsor"))

            # Therapeutic area and status breakdown
            chart_c3, chart_c4 = st.columns(2)
            with chart_c3:
                status_counts = {}
                for s in studies:
                    ss = s.get("status", "Unknown")
                    status_counts[ss] = status_counts.get(ss, 0) + 1
                st.markdown("**Studies by Status**")
                status_df = pd.DataFrame(
                    [{"Status": k, "Count": v} for k, v in status_counts.items()]
                )
                if not status_df.empty:
                    st.bar_chart(status_df.set_index("Status"))

            with chart_c4:
                # Timeline of studies created
                st.markdown("**Studies Created Over Time**")
                date_counts = {}
                for s in studies:
                    d = s.get("created_at", "")[:10]
                    if d:
                        date_counts[d] = date_counts.get(d, 0) + 1
                if date_counts:
                    timeline_df = pd.DataFrame(
                        [{"Date": k, "Count": v} for k, v in sorted(date_counts.items())]
                    )
                    st.bar_chart(timeline_df.set_index("Date"))

            st.divider()

            # Filter
            fc1, fc2 = st.columns(2)
            with fc1:
                filter_phase = st.multiselect("Filter by Phase", list(phases.keys()))
            with fc2:
                filter_search = st.text_input("Search by title", "")

            filtered = studies
            if filter_phase:
                filtered = [s for s in filtered if s.get("phase") in filter_phase]
            if filter_search:
                filtered = [s for s in filtered if filter_search.lower() in s.get("title", "").lower()]

            # Study cards
            for s in filtered:
                with st.expander(f"**{s['title']}** — {s['protocol_id']}"):
                    c1, c2, c3, c4 = st.columns(4)
                    c1.markdown(f"**Phase:** {s.get('phase', '-')}")
                    c2.markdown(f"**Sponsor:** {s.get('sponsor', '-')}")
                    c3.markdown(f"**Status:** {s.get('status', '-')}")
                    c4.markdown(f"**Created:** {s.get('created_at', '-')[:10]}")

                    bc1, bc2, bc3 = st.columns(3)
                    with bc1:
                        if st.button("📂 Load into Builder", key=f"load_{s['id']}", width="stretch"):
                            full = requests.get(f"{API_BASE}/studies/{s['id']}", headers=auth_headers(), timeout=10)
                            if full.status_code == 200:
                                raw = full.json()
                                mapped = _map_study_to_builder(raw)
                                st.session_state.study_data = mapped
                                # Reset dynamic lists so they reload from study_data
                                for key in ["objectives_list", "endpoints_list", "criteria_list",
                                             "interventions_list", "epochs_list", "cells_list"]:
                                    st.session_state.pop(key, None)
                                st.session_state.page = "protocol"
                                st.session_state.step = 0
                                st.rerun()
                    with bc2:
                        if st.button("📄 USDM JSON", key=f"usdm_{s['id']}", width="stretch"):
                            usdm = requests.get(f"{API_BASE}/protocol/usdm-export/{s['id']}", headers=auth_headers(), timeout=10)
                            if usdm.status_code == 200:
                                st.json(usdm.json())
                    with bc3:
                        if has_role("admin"):
                            if st.button("🗑️ Delete", key=f"del_{s['id']}", width="stretch"):
                                requests.delete(f"{API_BASE}/studies/{s['id']}", headers=auth_headers(), timeout=10)
                                st.rerun()
        else:
            st.error("Failed to load studies")
    except requests.ConnectionError:
        st.error("Cannot reach the API.")


def _map_study_to_builder(raw: dict) -> dict:
    """Map a stored study graph dict back into the builder's session format."""
    return {
        "identification": {
            "title": raw.get("title", ""),
            "short_title": raw.get("short_title", ""),
            "protocol_id": raw.get("protocol_id", ""),
            "version": raw.get("version", "1.0"),
            "version_date": raw.get("version_date", str(date.today())),
            "sponsor": raw.get("sponsor", ""),
            "phase": raw.get("phase", "Phase I"),
            "study_type": raw.get("study_type", "Interventional"),
            "therapeutic_area": raw.get("therapeutic_area", ""),
            "indication": raw.get("indication", ""),
        },
        "rationale": raw.get("rationale", {}),
        "objectives_and_endpoints": {
            "objectives": raw.get("objectives", []),
            "endpoints": raw.get("endpoints", []),
        },
        "design": {
            "randomization": raw.get("design", {}).get("randomization", "None"),
            "blinding": raw.get("design", {}).get("blinding", "Open-label"),
            "allocation_ratio": raw.get("design", {}).get("allocation_ratio"),
            "number_of_arms": raw.get("design", {}).get("number_of_arms", 2),
            "study_duration": raw.get("design", {}).get("study_duration", 24),
            "duration_unit": raw.get("design", {}).get("duration_unit", "Months"),
            "treatment_duration": raw.get("design", {}).get("treatment_duration"),
            "treatment_duration_unit": raw.get("design", {}).get("treatment_duration_unit"),
            "follow_up_duration": raw.get("design", {}).get("follow_up_duration"),
            "follow_up_duration_unit": raw.get("design", {}).get("follow_up_duration_unit"),
            "adaptive_design": raw.get("design", {}).get("adaptive_design", False),
            "adaptive_design_details": raw.get("design", {}).get("adaptive_design_details"),
            "arms": [
                {"name": a.get("name", ""), "type": a.get("type", "Experimental"),
                 "description": a.get("description", ""), "size": a.get("size", 0)}
                for a in raw.get("arms", [])
            ],
            "epochs": [
                {
                    "name": ep.get("name", ""),
                    "type": ep.get("type", "Treatment"),
                    "order": ep.get("sequence_order", i + 1),
                    "duration": ep.get("duration", 0),
                    "duration_unit": ep.get("duration_unit", "Weeks"),
                    "description": ep.get("description", ""),
                    "encounters": [
                        {
                            "name": enc.get("name", ""),
                            "description": enc.get("description", ""),
                            "visit_window": enc.get("visit_window", ""),
                            "activities": enc.get("activities", []),
                        }
                        for enc in ep.get("encounters", [])
                    ],
                }
                for i, ep in enumerate(raw.get("epochs", []))
            ],
            "study_cells": raw.get("study_cells", []),
        },
        "population": {
            "target_population_description": raw.get("population", {}).get("target_population_description", ""),
            "min_age": raw.get("population", {}).get("min_age", 18),
            "max_age": raw.get("population", {}).get("max_age", 99),
            "sex": raw.get("population", {}).get("sex", "Both"),
            "target_sample_size": raw.get("population", {}).get("target_sample_size", 100),
            "criteria": raw.get("criteria", []),
        },
        "interventions": [
            {
                "name": iv.get("name", ""), "type": iv.get("type", "Drug"),
                "description": iv.get("description", ""), "dose": iv.get("dose", ""),
                "route": iv.get("route", ""), "frequency": iv.get("frequency", ""),
                "duration": iv.get("duration", ""),
            }
            for iv in raw.get("interventions", [])
        ],
        "statistical_considerations": {
            "sample_size_justification": raw.get("statistical_plan", {}).get("sample_size_justification", ""),
            "primary_analysis_method": raw.get("statistical_plan", {}).get("primary_analysis_method", ""),
            "significance_level": raw.get("statistical_plan", {}).get("significance_level", 0.05),
            "power": raw.get("statistical_plan", {}).get("power", 0.8),
            "interim_analysis": raw.get("statistical_plan", {}).get("interim_analysis", False),
            "interim_analysis_details": raw.get("statistical_plan", {}).get("interim_analysis_details", ""),
            "missing_data_handling": raw.get("statistical_plan", {}).get("missing_data_handling", ""),
        },
        "safety": {
            "adverse_event_reporting": raw.get("safety_plan", {}).get("adverse_event_reporting", ""),
            "serious_adverse_event_process": raw.get("safety_plan", {}).get("serious_adverse_event_process", ""),
            "data_safety_monitoring_board": raw.get("safety_plan", {}).get("data_safety_monitoring_board", False),
            "dsmb_details": raw.get("safety_plan", {}).get("dsmb_details", ""),
            "stopping_rules": raw.get("safety_plan", {}).get("stopping_rules", ""),
        },
    }


# ── Admin Page ────────────────────────────────────────────────────────────────

def show_admin():
    st.markdown("""
    <div class="main-header">
        <h1>👥 User Management</h1>
        <p>Create and manage user accounts and roles</p>
    </div>
    """, unsafe_allow_html=True)

    if not has_role("admin"):
        st.error("Admin access required.")
        return

    # List users
    try:
        resp = requests.get(f"{API_BASE}/auth/users", headers=auth_headers(), timeout=10)
        if resp.status_code == 200:
            users = resp.json()
            st.subheader(f"Users ({len(users)})")
            for u in users:
                st.markdown(
                    f"- **{u['full_name']}** ({u['email']}) — "
                    f"`{u['role']}` — Created: {u['created_at'][:10]}"
                )
        else:
            st.error("Failed to load users")
    except requests.ConnectionError:
        st.error("Cannot reach the API.")

    st.divider()
    st.subheader("Register New User")
    with st.form("register_form"):
        r_name = st.text_input("Full Name")
        r_email = st.text_input("Email")
        r_pass = st.text_input("Password", type="password")
        r_role = st.selectbox("Role", ["viewer", "reviewer", "medical_writer", "admin"])
        submitted = st.form_submit_button("Register User", type="primary")
        if submitted and r_name and r_email and r_pass:
            try:
                resp = requests.post(
                    f"{API_BASE}/auth/register",
                    json={"email": r_email, "full_name": r_name, "password": r_pass, "role": r_role},
                    headers=auth_headers(), timeout=10)
                if resp.status_code == 200:
                    st.success(f"User {r_email} created!")
                    st.rerun()
                else:
                    st.error(f"Failed: {resp.json().get('detail', resp.text)}")
            except requests.ConnectionError:
                st.error("Cannot reach the API.")


# ── Visual Schedule of Activities (SOA) ──────────────────────────────────────

def render_soa_grid():
    """Render a visual SOA grid from epoch/encounter/activity data."""
    design = st.session_state.study_data.get("design", {})
    epochs = design.get("epochs", [])
    if not epochs:
        st.info("No epochs defined. Add epochs in the Study Schedule step to see the SOA grid.")
        return

    # Collect all unique activities and encounters
    all_activities = []
    all_encounters = []
    for epoch in sorted(epochs, key=lambda e: e.get("order", 0)):
        for enc in epoch.get("encounters", []):
            col_label = f"{epoch['name']}\n{enc['name']}"
            all_encounters.append(col_label)
            for act in enc.get("activities", []):
                if act["name"] not in all_activities:
                    all_activities.append(act["name"])

    if not all_activities or not all_encounters:
        st.info("Add encounters and activities to see the SOA grid.")
        return

    # Build matrix
    matrix = {act: {} for act in all_activities}
    for epoch in sorted(epochs, key=lambda e: e.get("order", 0)):
        for enc in epoch.get("encounters", []):
            col_label = f"{epoch['name']}\n{enc['name']}"
            for act in enc.get("activities", []):
                matrix[act["name"]][col_label] = "✓" if not act.get("is_conditional") else "○"

    # Convert to DataFrame
    df = pd.DataFrame(matrix).T
    df = df.reindex(columns=all_encounters, fill_value="")
    df.index.name = "Activity"

    st.dataframe(df, width="stretch", height=min(len(all_activities) * 40 + 50, 600))


# ── Navigation Helpers ────────────────────────────────────────────────────────

def next_step():
    st.session_state.step = min(st.session_state.step + 1, len(STEPS) - 1)

def prev_step():
    st.session_state.step = max(st.session_state.step - 1, 0)

def nav_buttons():
    col1, col2, col3 = st.columns([1, 6, 1])
    with col1:
        if st.session_state.step > 0:
            st.button("← Back", on_click=prev_step, width="stretch")
    with col3:
        if st.session_state.step < len(STEPS) - 1:
            st.button("Next →", on_click=next_step, width="stretch")


# ── Step 0: Study Identification ─────────────────────────────────────────────

def step_identification():
    st.markdown('<div class="section-header"><h2>1. Study Identification</h2><p>Provide basic identifying information for the clinical study</p></div>', unsafe_allow_html=True)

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

        submitted = st.form_submit_button("Save & Continue", type="primary", width="stretch")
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

    nav_buttons()


# ── Step 1: Scientific Rationale ─────────────────────────────────────────────

def step_rationale():
    st.markdown('<div class="section-header"><h2>2. Scientific Rationale</h2><p>Provide the scientific background and justification for this study</p></div>', unsafe_allow_html=True)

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

        submitted = st.form_submit_button("Save & Continue", type="primary", width="stretch")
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
    st.markdown('<div class="section-header"><h2>3. Objectives & Endpoints</h2><p>Define what the study aims to achieve and how outcomes will be measured</p></div>', unsafe_allow_html=True)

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
    if st.button("Save & Continue", type="primary", width="stretch"):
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
    st.markdown('<div class="section-header"><h2>4. Study Design</h2><p>Define the overall study design, randomization, blinding, and duration</p></div>', unsafe_allow_html=True)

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

        submitted = st.form_submit_button("Save & Continue", type="primary", width="stretch")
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
                "arms": st.session_state.get("arms_list", []),
            }
            next_step()
            st.rerun()

    # ── Study Arms (outside form for dynamic interaction) ──
    st.divider()
    st.subheader("Study Arms")
    st.caption("Define the treatment arms for this study.")

    existing_arms = d.get("arms", [])
    if "arms_list" not in st.session_state:
        st.session_state.arms_list = existing_arms if existing_arms else []

    arm_type_options = ["Experimental", "Active Comparator", "Placebo Comparator",
                        "Sham Comparator", "No Intervention", "Other"]

    for i, arm in enumerate(st.session_state.arms_list):
        with st.expander(f"Arm {i + 1}: {arm.get('name', 'New Arm')}", expanded=(i == 0)):
            ac1, ac2 = st.columns(2)
            with ac1:
                st.session_state.arms_list[i]["name"] = st.text_input(
                    "Arm Name *", value=arm.get("name", ""), key=f"arm_name_{i}")
                cur_type = arm.get("type", "Experimental")
                tidx = arm_type_options.index(cur_type) if cur_type in arm_type_options else 0
                st.session_state.arms_list[i]["type"] = st.selectbox(
                    "Arm Type *", arm_type_options, index=tidx, key=f"arm_type_{i}")
            with ac2:
                st.session_state.arms_list[i]["description"] = st.text_input(
                    "Description", value=arm.get("description", ""), key=f"arm_desc_{i}")
                st.session_state.arms_list[i]["size"] = st.number_input(
                    "Planned Size", min_value=0, value=arm.get("size", 0), key=f"arm_size_{i}")
            if st.button("🗑️ Remove Arm", key=f"rm_arm_{i}"):
                st.session_state.arms_list.pop(i)
                st.rerun()

    if st.button("➕ Add Arm"):
        st.session_state.arms_list.append(
            {"name": "", "type": "Experimental", "description": "", "size": 0}
        )
        st.rerun()

    nav_buttons()


# ── Step 4: Study Schedule (USDM) ────────────────────────────────────────────

def step_schedule():
    st.markdown('<div class="section-header"><h2>5. Study Schedule (USDM)</h2><p>Define study epochs, visits/encounters, and activities per USDM standard</p></div>', unsafe_allow_html=True)

    d = st.session_state.study_data.get("design", {})

    if "epochs_list" not in st.session_state:
        existing = d.get("epochs", [])
        st.session_state.epochs_list = existing if existing else []

    if "cells_list" not in st.session_state:
        existing = d.get("study_cells", [])
        st.session_state.cells_list = existing if existing else []

    # ── Epochs ──
    st.subheader("Study Epochs")
    st.caption("Epochs are major study phases (e.g. Screening, Treatment, Follow-up).")

    epoch_types = ["Screening", "Run-in", "Treatment", "Follow-up", "Washout"]
    dur_units = ["Days", "Weeks", "Months", "Years"]

    for i, ep in enumerate(st.session_state.epochs_list):
        with st.expander(f"Epoch {i + 1}: {ep.get('name', 'New Epoch')}", expanded=(i == 0)):
            c1, c2, c3 = st.columns([3, 2, 2])
            with c1:
                st.session_state.epochs_list[i]["name"] = st.text_input(
                    "Epoch Name", value=ep.get("name", ""), key=f"ep_name_{i}")
            with c2:
                cur_type = ep.get("type", "Screening")
                idx = epoch_types.index(cur_type) if cur_type in epoch_types else 0
                st.session_state.epochs_list[i]["type"] = st.selectbox(
                    "Type", epoch_types, index=idx, key=f"ep_type_{i}")
            with c3:
                st.session_state.epochs_list[i]["order"] = st.number_input(
                    "Order", min_value=1, value=ep.get("order", i + 1), key=f"ep_order_{i}")

            c4, c5 = st.columns(2)
            with c4:
                st.session_state.epochs_list[i]["duration"] = st.number_input(
                    "Duration", min_value=0, value=ep.get("duration", 0), key=f"ep_dur_{i}")
            with c5:
                cur_u = ep.get("duration_unit", "Weeks")
                uidx = dur_units.index(cur_u) if cur_u in dur_units else 1
                st.session_state.epochs_list[i]["duration_unit"] = st.selectbox(
                    "Unit", dur_units, index=uidx, key=f"ep_duru_{i}")

            st.session_state.epochs_list[i]["description"] = st.text_input(
                "Description", value=ep.get("description", ""), key=f"ep_desc_{i}")

            # ── Encounters within this epoch ──
            st.markdown("**Visits / Encounters**")
            if "encounters" not in st.session_state.epochs_list[i]:
                st.session_state.epochs_list[i]["encounters"] = []

            encounters = st.session_state.epochs_list[i]["encounters"]
            for j, enc in enumerate(encounters):
                ec1, ec2, ec3 = st.columns([3, 3, 1])
                with ec1:
                    encounters[j]["name"] = st.text_input(
                        "Visit Name", value=enc.get("name", ""), key=f"enc_name_{i}_{j}")
                with ec2:
                    encounters[j]["visit_window"] = st.text_input(
                        "Window", value=enc.get("visit_window", ""), key=f"enc_win_{i}_{j}",
                        placeholder="e.g. ±3 days")
                with ec3:
                    if st.button("🗑️", key=f"del_enc_{i}_{j}"):
                        encounters.pop(j)
                        st.rerun()

                # Activities within this encounter
                if "activities" not in encounters[j]:
                    encounters[j]["activities"] = []
                acts = encounters[j]["activities"]
                act_types = [
                    "Informed Consent", "Physical Examination", "Vital Signs", "ECG",
                    "Laboratory", "Imaging", "Assessment", "Questionnaire",
                    "Drug Administration", "Procedure", "Randomization", "Data Collection",
                ]
                for k, act in enumerate(acts):
                    ac1, ac2, ac3 = st.columns([3, 3, 1])
                    with ac1:
                        acts[k]["name"] = st.text_input(
                            "Activity", value=act.get("name", ""), key=f"act_name_{i}_{j}_{k}")
                    with ac2:
                        cur_at = act.get("type", "Procedure")
                        atidx = act_types.index(cur_at) if cur_at in act_types else 0
                        acts[k]["type"] = st.selectbox(
                            "Type", act_types, index=atidx, key=f"act_type_{i}_{j}_{k}")
                    with ac3:
                        if st.button("✖", key=f"del_act_{i}_{j}_{k}"):
                            acts.pop(k)
                            st.rerun()

                if st.button(f"+ Activity", key=f"add_act_{i}_{j}"):
                    encounters[j]["activities"].append({"name": "", "type": "Procedure", "is_conditional": False})
                    st.rerun()

            if st.button(f"+ Add Visit to {ep.get('name', 'Epoch')}", key=f"add_enc_{i}"):
                encounters.append({"name": "", "visit_window": "", "activities": []})
                st.rerun()

            if st.button(f"Remove Epoch", key=f"del_ep_{i}", type="secondary"):
                st.session_state.epochs_list.pop(i)
                st.rerun()

    if st.button("+ Add Epoch", type="secondary"):
        st.session_state.epochs_list.append({
            "name": "", "type": "Screening", "order": len(st.session_state.epochs_list) + 1,
            "duration": 0, "duration_unit": "Weeks", "description": "", "encounters": [],
        })
        st.rerun()

    # ── Study Cells (Arm × Epoch) ──
    st.divider()
    st.subheader("Study Design Matrix (Arm × Epoch)")
    st.caption("Define what happens at the intersection of each arm and epoch.")

    arms = d.get("arms", [])
    arm_names = [a.get("name", f"Arm {i+1}") for i, a in enumerate(arms)]
    epoch_names = [e.get("name", f"Epoch {i+1}") for i, e in enumerate(st.session_state.epochs_list) if e.get("name")]

    if arm_names and epoch_names:
        for i, cell in enumerate(st.session_state.cells_list):
            cc1, cc2, cc3, cc4 = st.columns([2, 2, 4, 1])
            with cc1:
                cur_arm = cell.get("arm_name", arm_names[0])
                aidx = arm_names.index(cur_arm) if cur_arm in arm_names else 0
                st.session_state.cells_list[i]["arm_name"] = st.selectbox(
                    "Arm", arm_names, index=aidx, key=f"cell_arm_{i}")
            with cc2:
                cur_ep = cell.get("epoch_name", epoch_names[0])
                eidx = epoch_names.index(cur_ep) if cur_ep in epoch_names else 0
                st.session_state.cells_list[i]["epoch_name"] = st.selectbox(
                    "Epoch", epoch_names, index=eidx, key=f"cell_ep_{i}")
            with cc3:
                st.session_state.cells_list[i]["description"] = st.text_input(
                    "Description", value=cell.get("description", ""), key=f"cell_desc_{i}")
            with cc4:
                if st.button("🗑️", key=f"del_cell_{i}"):
                    st.session_state.cells_list.pop(i)
                    st.rerun()

        if st.button("+ Add Cell"):
            st.session_state.cells_list.append({
                "arm_name": arm_names[0], "epoch_name": epoch_names[0], "description": "",
            })
            st.rerun()
    elif not arm_names:
        st.info("Go back to Study Design and define study arms first to build the design matrix.")
    elif not epoch_names:
        st.info("Add at least one epoch above to build the design matrix.")

    st.divider()
    if st.button("Save & Continue", type="primary", width="stretch"):
        st.session_state.study_data.setdefault("design", {})["epochs"] = st.session_state.epochs_list
        st.session_state.study_data["design"]["study_cells"] = st.session_state.cells_list
        next_step()
        st.rerun()

    nav_buttons()


# ── Step 5: Study Population ─────────────────────────────────────────────────

def step_population():
    st.markdown('<div class="section-header"><h2>6. Study Population</h2><p>Define the target population and eligibility criteria</p></div>', unsafe_allow_html=True)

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
    if st.button("Save & Continue", type="primary", width="stretch"):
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
    st.markdown('<div class="section-header"><h2>7. Study Interventions</h2><p>Describe the study intervention(s)</p></div>', unsafe_allow_html=True)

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
    if st.button("Save & Continue", type="primary", width="stretch"):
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
    st.markdown('<div class="section-header"><h2>8. Statistical Considerations</h2><p>Define the statistical analysis plan</p></div>', unsafe_allow_html=True)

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

        submitted = st.form_submit_button("Save & Continue", type="primary", width="stretch")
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
    st.markdown('<div class="section-header"><h2>9. Safety Monitoring</h2><p>Define safety reporting and monitoring plans</p></div>', unsafe_allow_html=True)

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

        submitted = st.form_submit_button("Save & Continue", type="primary", width="stretch")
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
    st.markdown('<div class="section-header"><h2>10. Review & Generate Protocol</h2><p>Validate, generate, and export your clinical protocol</p></div>', unsafe_allow_html=True)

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
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        if st.button("🔍 Validate (SPIRIT)", type="secondary", width="stretch"):
            payload = _build_payload(sd)
            if payload:
                try:
                    resp = requests.post(f"{API_BASE}/studies/validate", json=payload, headers=auth_headers(), timeout=30)
                    if resp.status_code == 200:
                        st.session_state.validation_report = resp.json()
                        st.session_state.active_output = "validate"
                    else:
                        st.error(f"Validation failed: {resp.text}")
                except requests.ConnectionError:
                    st.error("Cannot reach the API. Ensure the backend is running.")

    with col2:
        if st.button("📄 Generate Protocol", type="primary", width="stretch"):
            payload = _build_payload(sd)
            if payload:
                try:
                    resp = requests.post(f"{API_BASE}/protocol/generate-from-input", json=payload, headers=auth_headers(), timeout=60)
                    if resp.status_code == 200:
                        st.session_state.generated_protocol = resp.json()
                        st.session_state.active_output = "generate"
                    else:
                        st.error(f"Generation failed: {resp.text}")
                except requests.ConnectionError:
                    st.error("Cannot reach the API. Ensure the backend is running.")

    with col3:
        if st.button("📥 Export Word", type="secondary", width="stretch"):
            payload = _build_payload(sd)
            if payload:
                try:
                    resp = requests.post(f"{API_BASE}/protocol/export-from-input", json=payload, headers=auth_headers(), timeout=60)
                    if resp.status_code == 200:
                        st.session_state.word_bytes = resp.content
                        st.session_state.active_output = "word"
                    else:
                        st.error(f"Export failed: {resp.text}")
                except requests.ConnectionError:
                    st.error("Cannot reach the API. Ensure the backend is running.")

    with col4:
        if st.button("📑 Preview PDF", type="secondary", width="stretch"):
            payload = _build_payload(sd)
            if payload:
                try:
                    resp = requests.post(f"{API_BASE}/protocol/pdf-from-input", json=payload, headers=auth_headers(), timeout=60)
                    if resp.status_code == 200:
                        st.session_state.pdf_bytes = resp.content
                        st.session_state.active_output = "pdf"
                    else:
                        st.error(f"PDF generation failed: {resp.text}")
                except requests.ConnectionError:
                    st.error("Cannot reach the API. Ensure the backend is running.")

    with col5:
        if st.button("🧬 USDM JSON", type="secondary", width="stretch"):
            payload = _build_payload(sd)
            if payload:
                try:
                    resp = requests.post(f"{API_BASE}/protocol/usdm-export-from-input", json=payload, headers=auth_headers(), timeout=60)
                    if resp.status_code == 200:
                        st.session_state.usdm_json = resp.json()
                        st.session_state.active_output = "usdm"
                    else:
                        st.error(f"USDM export failed: {resp.text}")
                except requests.ConnectionError:
                    st.error("Cannot reach the API. Ensure the backend is running.")

    # ── Output: Validation report ──
    if st.session_state.active_output == "validate" and st.session_state.validation_report:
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

    # ── Output: PDF preview ──
    if st.session_state.active_output == "pdf" and st.session_state.pdf_bytes:
        st.divider()
        st.subheader("PDF Preview")
        pdf_b64 = base64.b64encode(st.session_state.pdf_bytes).decode("utf-8")
        pdf_display = (
            f'<iframe src="data:application/pdf;base64,{pdf_b64}" '
            f'width="100%" height="800" type="application/pdf"></iframe>'
        )
        st.markdown(pdf_display, unsafe_allow_html=True)

        st.download_button(
            "⬇️ Download PDF",
            data=st.session_state.pdf_bytes,
            file_name=f"{sd.get('identification', {}).get('protocol_id', 'protocol')}.pdf",
            mime="application/pdf",
        )

    # ── Output: Word download ──
    if st.session_state.active_output == "word" and st.session_state.get("word_bytes"):
        st.divider()
        st.subheader("Word Document Ready")
        st.download_button(
            "⬇️ Download .docx",
            data=st.session_state.word_bytes,
            file_name=f"{sd.get('identification', {}).get('protocol_id', 'protocol')}.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

    # ── Output: Generated protocol preview ──
    if st.session_state.active_output == "generate" and st.session_state.generated_protocol:
        st.divider()
        st.subheader("Generated Protocol Preview")

        protocol = st.session_state.generated_protocol
        for section in protocol.get("sections", []):
            with st.expander(f"Section {section['number']}: {section['title']}"):
                st.text(section["content"])
                for sub in section.get("subsections", []):
                    st.markdown(f"**{sub['number']} {sub['title']}**")
                    st.text(sub["content"])

    # ── Output: USDM JSON export ──
    if st.session_state.active_output == "usdm" and st.session_state.get("usdm_json"):
        st.divider()
        st.subheader("USDM 3.0 JSON Export")
        usdm_data = st.session_state.usdm_json
        st.json(usdm_data)
        import json as _json
        usdm_str = _json.dumps(usdm_data, indent=2)
        st.download_button(
            "⬇️ Download USDM JSON",
            data=usdm_str,
            file_name=f"{sd.get('identification', {}).get('protocol_id', 'protocol')}_usdm.json",
            mime="application/json",
        )

    # ── Visual Schedule of Activities grid ──
    st.divider()
    st.subheader("Schedule of Activities (SOA)")
    render_soa_grid()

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


# ── Profile Page ──────────────────────────────────────────────────────────────

def show_profile():
    st.markdown("""
    <div class="main-header">
        <h1>👤 My Profile</h1>
        <p>Manage your account settings and security</p>
    </div>
    """, unsafe_allow_html=True)

    # Fetch current user info
    try:
        resp = requests.get(f"{API_BASE}/auth/me", headers=auth_headers(), timeout=10)
        if resp.status_code == 200:
            user = resp.json()
            st.subheader("Profile Information")
            st.markdown(f"**Name:** {user['full_name']}")
            st.markdown(f"**Email:** {user['email']}")
            st.markdown(f"**Role:** {user['role'].replace('_', ' ').title()}")
            st.markdown(f"**Joined:** {user['created_at'][:10]}")

            # Update profile
            st.divider()
            st.subheader("Update Profile")
            with st.form("profile_form"):
                new_name = st.text_input("Full Name", value=user["full_name"])
                new_email = st.text_input("Email", value=user["email"])
                submitted = st.form_submit_button("Update Profile", type="primary")
                if submitted:
                    payload = {}
                    if new_name != user["full_name"]:
                        payload["full_name"] = new_name
                    if new_email != user["email"]:
                        payload["email"] = new_email
                    if payload:
                        update_resp = requests.put(f"{API_BASE}/auth/profile",
                                                   json=payload, headers=auth_headers(), timeout=10)
                        if update_resp.status_code == 200:
                            updated = update_resp.json()
                            st.session_state.auth_name = updated["full_name"]
                            st.success("Profile updated!")
                            st.rerun()
                        else:
                            st.error(f"Failed: {update_resp.json().get('detail', update_resp.text)}")
                    else:
                        st.info("No changes detected.")

            # Change password
            st.divider()
            st.subheader("Change Password")
            with st.form("password_form"):
                cur_pass = st.text_input("Current Password", type="password")
                new_pass = st.text_input("New Password", type="password")
                confirm_pass = st.text_input("Confirm New Password", type="password")
                submitted = st.form_submit_button("Change Password", type="primary")
                if submitted:
                    if not cur_pass or not new_pass:
                        st.error("Please fill in all fields.")
                    elif new_pass != confirm_pass:
                        st.error("New passwords do not match.")
                    elif len(new_pass) < 6:
                        st.error("Password must be at least 6 characters.")
                    else:
                        pw_resp = requests.post(
                            f"{API_BASE}/auth/change-password",
                            json={"current_password": cur_pass, "new_password": new_pass},
                            headers=auth_headers(), timeout=10,
                        )
                        if pw_resp.status_code == 200:
                            st.success("Password changed successfully!")
                        else:
                            st.error(f"Failed: {pw_resp.json().get('detail', pw_resp.text)}")
        else:
            st.error("Failed to load profile.")
    except requests.ConnectionError:
        st.error("Cannot reach the API.")


# ── Protocol Comparison Page ──────────────────────────────────────────────────

def show_compare():
    st.markdown("""
    <div class="main-header">
        <h1>🔀 Protocol Comparison</h1>
        <p>Compare two saved studies side-by-side to track differences</p>
    </div>
    """, unsafe_allow_html=True)

    try:
        resp = requests.get(f"{API_BASE}/studies/", headers=auth_headers(), timeout=10)
        if resp.status_code != 200:
            st.error("Failed to load studies.")
            return
        studies = resp.json()
        if len(studies) < 2:
            st.info("You need at least 2 saved studies to compare.")
            return

        study_options = {f"{s['title']} ({s['protocol_id']})": s["id"] for s in studies}
        labels = list(study_options.keys())

        col1, col2 = st.columns(2)
        with col1:
            sel1 = st.selectbox("Study A", labels, index=0)
        with col2:
            sel2 = st.selectbox("Study B", labels, index=min(1, len(labels) - 1))

        if st.button("Compare", type="primary", width="stretch"):
            id1 = study_options[sel1]
            id2 = study_options[sel2]

            r1 = requests.get(f"{API_BASE}/studies/{id1}", headers=auth_headers(), timeout=10)
            r2 = requests.get(f"{API_BASE}/studies/{id2}", headers=auth_headers(), timeout=10)

            if r1.status_code != 200 or r2.status_code != 200:
                st.error("Failed to load one or both studies.")
                return

            s1 = r1.json()
            s2 = r2.json()

            st.divider()

            # Comparison sections
            _compare_section("Study Identification", {
                "Title": (s1.get("title"), s2.get("title")),
                "Protocol ID": (s1.get("protocol_id"), s2.get("protocol_id")),
                "Phase": (s1.get("phase"), s2.get("phase")),
                "Sponsor": (s1.get("sponsor"), s2.get("sponsor")),
                "Indication": (s1.get("indication"), s2.get("indication")),
                "Study Type": (s1.get("study_type"), s2.get("study_type")),
            })

            _compare_section("Study Design", {
                "Randomization": (s1.get("design", {}).get("randomization"),
                                  s2.get("design", {}).get("randomization")),
                "Blinding": (s1.get("design", {}).get("blinding"),
                             s2.get("design", {}).get("blinding")),
                "Number of Arms": (s1.get("design", {}).get("number_of_arms"),
                                   s2.get("design", {}).get("number_of_arms")),
                "Study Duration": (f"{s1.get('design', {}).get('study_duration', '')} {s1.get('design', {}).get('duration_unit', '')}",
                                   f"{s2.get('design', {}).get('study_duration', '')} {s2.get('design', {}).get('duration_unit', '')}"),
            })

            _compare_section("Population", {
                "Sample Size": (s1.get("population", {}).get("target_sample_size"),
                                s2.get("population", {}).get("target_sample_size")),
                "Age Range": (f"{s1.get('population', {}).get('min_age', '')}-{s1.get('population', {}).get('max_age', '')}",
                              f"{s2.get('population', {}).get('min_age', '')}-{s2.get('population', {}).get('max_age', '')}"),
                "Sex": (s1.get("population", {}).get("sex"), s2.get("population", {}).get("sex")),
            })

            _compare_list("Objectives",
                          [o.get("description", "") for o in s1.get("objectives", [])],
                          [o.get("description", "") for o in s2.get("objectives", [])])

            _compare_list("Interventions",
                          [f"{i.get('name', '')} ({i.get('dose', '')})" for i in s1.get("interventions", [])],
                          [f"{i.get('name', '')} ({i.get('dose', '')})" for i in s2.get("interventions", [])])

            # Safety comparison
            _compare_section("Safety", {
                "DSMB": (str(s1.get("safety_plan", {}).get("data_safety_monitoring_board", "")),
                         str(s2.get("safety_plan", {}).get("data_safety_monitoring_board", ""))),
                "AE Reporting": (s1.get("safety_plan", {}).get("adverse_event_reporting", "")[:80],
                                 s2.get("safety_plan", {}).get("adverse_event_reporting", "")[:80]),
            })

    except requests.ConnectionError:
        st.error("Cannot reach the API.")


def _compare_section(title: str, fields: dict):
    """Render a comparison section with diff highlighting."""
    st.subheader(title)
    for label, (val_a, val_b) in fields.items():
        a_str = str(val_a) if val_a else "—"
        b_str = str(val_b) if val_b else "—"
        changed = a_str != b_str
        icon = "🔴" if changed else "🟢"
        col1, col2, col3 = st.columns([2, 4, 4])
        col1.markdown(f"{icon} **{label}**")
        col2.markdown(f"**A:** {a_str}")
        col3.markdown(f"**B:** {b_str}")


def _compare_list(title: str, list_a: list, list_b: list):
    """Compare two lists side-by-side."""
    st.subheader(title)
    max_len = max(len(list_a), len(list_b))
    if max_len == 0:
        st.info("No items in either study.")
        return
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Study A**")
        for item in list_a:
            st.markdown(f"- {item}")
        if not list_a:
            st.markdown("_None_")
    with col2:
        st.markdown("**Study B**")
        for item in list_b:
            st.markdown(f"- {item}")
        if not list_b:
            st.markdown("_None_")


# ── Reviews & Collaboration Page ──────────────────────────────────────────────

SECTION_LABELS = {
    "identification": "Study Identification",
    "rationale": "Scientific Rationale",
    "objectives_and_endpoints": "Objectives & Endpoints",
    "design": "Study Design",
    "population": "Study Population",
    "interventions": "Interventions",
    "statistical_considerations": "Statistical Considerations",
    "safety": "Safety Monitoring",
}

ROLE_BADGES = {
    "admin": ("Admin", "#E74C3C"),
    "medical_writer": ("Medical Writer", "#2980B9"),
    "reviewer": ("Reviewer", "#E67E22"),
    "viewer": ("Viewer", "#95A5A6"),
}


def _fetch_study_section_preview(study_id: str, section: str, field: str | None = None) -> str:
    """Fetch a study and return a readable preview of the given section."""
    try:
        resp = requests.get(f"{API_BASE}/studies/{study_id}", headers=auth_headers(), timeout=10)
        if resp.status_code != 200:
            return "_Could not load study data._"
        raw = resp.json()

        # Map section key to the data in the study
        section_map = {
            "identification": lambda r: {
                "Title": r.get("title", ""),
                "Protocol ID": r.get("protocol_id", ""),
                "Phase": r.get("phase", ""),
                "Sponsor": r.get("sponsor", ""),
                "Indication": r.get("indication", ""),
                "Therapeutic Area": r.get("therapeutic_area", ""),
                "Study Type": r.get("study_type", ""),
            },
            "rationale": lambda r: r.get("rationale", {}),
            "objectives_and_endpoints": lambda r: {
                "Objectives": [o.get("description", "") for o in r.get("objectives", [])],
                "Endpoints": [e.get("description", "") for e in r.get("endpoints", [])],
            },
            "design": lambda r: {
                "Randomization": r.get("design", {}).get("randomization", ""),
                "Blinding": r.get("design", {}).get("blinding", ""),
                "Arms": r.get("design", {}).get("number_of_arms", ""),
                "Duration": f"{r.get('design', {}).get('study_duration', '')} {r.get('design', {}).get('duration_unit', '')}",
            },
            "population": lambda r: {
                "Description": r.get("population", {}).get("target_population_description", ""),
                "Sample Size": r.get("population", {}).get("target_sample_size", ""),
                "Age": f"{r.get('population', {}).get('min_age', '')}-{r.get('population', {}).get('max_age', '')}",
                "Criteria Count": len(r.get("criteria", [])),
            },
            "interventions": lambda r: [
                f"{i.get('name', '')} — {i.get('dose', '')} {i.get('route', '')} {i.get('frequency', '')}"
                for i in r.get("interventions", [])
            ],
            "statistical_considerations": lambda r: {
                "Primary Method": r.get("statistical_plan", {}).get("primary_analysis_method", ""),
                "Sample Size Justification": r.get("statistical_plan", {}).get("sample_size_justification", "")[:200],
                "Alpha": r.get("statistical_plan", {}).get("significance_level", ""),
                "Power": r.get("statistical_plan", {}).get("power", ""),
            },
            "safety": lambda r: {
                "AE Reporting": r.get("safety_plan", {}).get("adverse_event_reporting", "")[:200],
                "DSMB": str(r.get("safety_plan", {}).get("data_safety_monitoring_board", "")),
            },
        }

        extractor = section_map.get(section)
        if not extractor:
            return "_Section data not available._"

        data = extractor(raw)

        # If a specific field is requested, narrow down
        if field and isinstance(data, dict):
            for k, v in data.items():
                if k.lower().replace(" ", "_") == field.lower().replace(" ", "_"):
                    return f"**{k}:** {v}"

        # Format as readable text
        if isinstance(data, dict):
            lines = []
            for k, v in data.items():
                if isinstance(v, list):
                    lines.append(f"**{k}:**")
                    for item in v:
                        lines.append(f"  - {item}")
                else:
                    val = str(v).strip()
                    if len(val) > 300:
                        val = val[:300] + "..."
                    lines.append(f"**{k}:** {val}")
            return "\n\n".join(lines)
        elif isinstance(data, list):
            return "\n".join(f"- {item}" for item in data)
        else:
            return str(data)
    except Exception:
        return "_Error loading section preview._"


def show_reviews():
    st.markdown("""
    <div class="main-header">
        <h1>🔍 Reviews & Collaboration</h1>
        <p>Manage review assignments, view pending reviews, and approve or reject sections</p>
    </div>
    """, unsafe_allow_html=True)

    tab_notif, tab_my, tab_assign = st.tabs([
        "🔔 Pending Reviews",
        "📋 All My Reviews",
        "➕ Assign Reviewer",
    ])

    # ── Tab 1: Pending Notifications ──
    with tab_notif:
        try:
            resp = requests.get(f"{API_BASE}/reviews/notifications", headers=auth_headers(), timeout=10)
            if resp.status_code == 200:
                notifs = resp.json()
                if not notifs:
                    st.markdown("""
                    <div style="text-align:center; padding:3rem 1rem;">
                        <div style="font-size:3rem;">🎉</div>
                        <h3 style="color:#27AE60;">All caught up!</h3>
                        <p style="color:#7F8C8D;">No pending reviews assigned to you.</p>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown(f"""
                    <div style="background:#FEF3E2; border-radius:10px; padding:0.8rem 1.2rem;
                                border-left:4px solid #E67E22; margin-bottom:1rem;">
                        <strong>🔔 {len(notifs)} pending review{'s' if len(notifs) != 1 else ''}</strong>
                        — Please review the sections below and approve or reject.
                    </div>
                    """, unsafe_allow_html=True)

                    for idx, n in enumerate(notifs):
                        section_label = SECTION_LABELS.get(n["section"], n["section"].replace("_", " ").title())
                        field_display = f" → **{n['field']}**" if n.get("field") else ""

                        with st.expander(
                            f"📌 {n['study_title']} — {section_label}{' → ' + n['field'] if n.get('field') else ''}",
                            expanded=True,
                        ):
                            # Header info
                            col_info, col_status = st.columns([4, 1])
                            with col_info:
                                st.markdown(f"**Study:** {n['study_title']}")
                                st.markdown(f"**Section:** {section_label}{field_display}")
                                st.markdown(f"**Assigned by:** {n['assigner_name']} ({n['assigned_by']})")
                                if n.get("message"):
                                    st.info(f"💬 Message: {n['message']}")
                                st.caption(f"Requested on: {n['created_at'][:10]}")
                            with col_status:
                                st.markdown(
                                    '<span class="review-pill pending">PENDING</span>',
                                    unsafe_allow_html=True,
                                )

                            # Section content preview
                            st.markdown("---")
                            st.markdown("**📄 Section Content to Review:**")
                            preview = _fetch_study_section_preview(
                                n["study_id"], n["section"], n.get("field"),
                            )
                            st.markdown(preview)

                            # Action: approve / reject
                            st.markdown("---")
                            comment = st.text_area(
                                "Your comment (optional)",
                                key=f"comment_{n['id']}",
                                placeholder="Add feedback or notes about this section...",
                                height=80,
                            )
                            ac1, ac2, ac3 = st.columns([2, 2, 4])
                            with ac1:
                                if st.button("✅ Approve", key=f"approve_{n['id']}",
                                             type="primary", width="stretch"):
                                    payload = {"comment": comment} if comment else {}
                                    r = requests.post(
                                        f"{API_BASE}/reviews/{n['id']}/approve",
                                        json=payload, headers=auth_headers(), timeout=10,
                                    )
                                    if r.status_code == 200:
                                        st.success("Section approved!")
                                        st.rerun()
                                    else:
                                        st.error(f"Failed: {r.json().get('detail', r.text)}")
                            with ac2:
                                if st.button("❌ Reject", key=f"reject_{n['id']}",
                                             type="secondary", width="stretch"):
                                    payload = {"comment": comment} if comment else {}
                                    r = requests.post(
                                        f"{API_BASE}/reviews/{n['id']}/reject",
                                        json=payload, headers=auth_headers(), timeout=10,
                                    )
                                    if r.status_code == 200:
                                        st.warning("Section rejected.")
                                        st.rerun()
                                    else:
                                        st.error(f"Failed: {r.json().get('detail', r.text)}")
            else:
                st.error("Failed to load notifications.")
        except requests.ConnectionError:
            st.error("Cannot reach the API.")

    # ── Tab 2: All My Reviews (history) ──
    with tab_my:
        try:
            resp = requests.get(f"{API_BASE}/reviews/my-reviews", headers=auth_headers(), timeout=10)
            if resp.status_code == 200:
                reviews = resp.json()
                if not reviews:
                    st.markdown("""
                    <div style="text-align:center; padding:2rem 1rem;">
                        <div style="font-size:2.5rem;">📋</div>
                        <p style="color:#7F8C8D;">No reviews have been assigned to you yet.</p>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    # Summary metrics
                    pending = sum(1 for r in reviews if r["status"] == "pending")
                    approved = sum(1 for r in reviews if r["status"] == "approved")
                    rejected = sum(1 for r in reviews if r["status"] == "rejected")

                    mc = st.columns(4)
                    mc[0].markdown(f'<div class="metric-card"><h3>{len(reviews)}</h3><p>Total Reviews</p></div>', unsafe_allow_html=True)
                    mc[1].markdown(f'<div class="metric-card warning"><h3>{pending}</h3><p>Pending</p></div>', unsafe_allow_html=True)
                    mc[2].markdown(f'<div class="metric-card success"><h3>{approved}</h3><p>Approved</p></div>', unsafe_allow_html=True)
                    mc[3].markdown(f'<div class="metric-card danger"><h3>{rejected}</h3><p>Rejected</p></div>', unsafe_allow_html=True)

                    st.divider()

                    # Filter by status
                    status_filter = st.selectbox(
                        "Filter by status",
                        ["All", "pending", "approved", "rejected"],
                        format_func=lambda x: x.title(),
                    )
                    filtered = reviews if status_filter == "All" else [r for r in reviews if r["status"] == status_filter]

                    for r in filtered:
                        status_cls = r["status"]
                        section_label = SECTION_LABELS.get(r["section"], r["section"].replace("_", " ").title())
                        with st.expander(
                            f"{r['study_title']} — {section_label} [{r['status'].upper()}]",
                            expanded=(r["status"] == "pending"),
                        ):
                            c1, c2 = st.columns([4, 1])
                            with c1:
                                st.markdown(f"**Study:** {r['study_title']}")
                                st.markdown(f"**Section:** {section_label}" +
                                            (f" → {r['field']}" if r.get('field') else ""))
                                st.markdown(f"**Assigned by:** {r['assigner_name']}")
                                st.caption(f"Created: {r['created_at'][:10]} · Updated: {r['updated_at'][:10]}")
                                if r.get("message"):
                                    st.info(f"💬 Writer's note: {r['message']}")
                                if r.get("comment"):
                                    st.success(f"📝 Your comment: {r['comment']}")
                            with c2:
                                st.markdown(
                                    f'<span class="review-pill {status_cls}">{r["status"].upper()}</span>',
                                    unsafe_allow_html=True,
                                )

                            # Show section preview for pending reviews
                            if r["status"] == "pending":
                                st.markdown("---")
                                st.markdown("**📄 Section Content:**")
                                preview = _fetch_study_section_preview(
                                    r["study_id"], r["section"], r.get("field"),
                                )
                                st.markdown(preview)
                                st.markdown("---")
                                comment = st.text_area(
                                    "Comment", key=f"my_comment_{r['id']}",
                                    placeholder="Add feedback...", height=80,
                                )
                                bc1, bc2 = st.columns(2)
                                with bc1:
                                    if st.button("✅ Approve", key=f"my_approve_{r['id']}",
                                                 type="primary", width="stretch"):
                                        payload = {"comment": comment} if comment else {}
                                        resp2 = requests.post(
                                            f"{API_BASE}/reviews/{r['id']}/approve",
                                            json=payload, headers=auth_headers(), timeout=10,
                                        )
                                        if resp2.status_code == 200:
                                            st.success("Approved!")
                                            st.rerun()
                                        else:
                                            st.error(f"Failed: {resp2.json().get('detail', resp2.text)}")
                                with bc2:
                                    if st.button("❌ Reject", key=f"my_reject_{r['id']}",
                                                 type="secondary", width="stretch"):
                                        payload = {"comment": comment} if comment else {}
                                        resp2 = requests.post(
                                            f"{API_BASE}/reviews/{r['id']}/reject",
                                            json=payload, headers=auth_headers(), timeout=10,
                                        )
                                        if resp2.status_code == 200:
                                            st.warning("Rejected.")
                                            st.rerun()
                                        else:
                                            st.error(f"Failed: {resp2.json().get('detail', resp2.text)}")
            else:
                st.error("Failed to load reviews.")
        except requests.ConnectionError:
            st.error("Cannot reach the API.")

    # ── Tab 3: Assign Reviewer ──
    with tab_assign:
        if not has_role("admin", "medical_writer"):
            st.info("Only admins and medical writers can assign reviewers.")
            return

        st.markdown("""
        <div class="section-header">
            <h2>Assign a Reviewer</h2>
            <p>Select a study, section, and a reviewer to create a review assignment</p>
        </div>
        """, unsafe_allow_html=True)

        try:
            # Load studies and users (use /reviewers endpoint accessible to all)
            studies_resp = requests.get(f"{API_BASE}/studies/", headers=auth_headers(), timeout=10)
            users_resp = requests.get(f"{API_BASE}/auth/reviewers", headers=auth_headers(), timeout=10)

            if studies_resp.status_code != 200:
                st.error("Failed to load studies.")
                return
            studies = studies_resp.json()
            if not studies:
                st.info("No studies available. Create a study first in the Protocol Builder.")
                return

            if users_resp.status_code != 200:
                st.error("Failed to load user list.")
                return
            users = users_resp.json()
            if not users:
                st.warning("No users found. Register users first.")
                return

            # Show user table with roles
            st.markdown("**Available Reviewers:**")
            user_table_rows = []
            for u in users:
                role_label, role_color = ROLE_BADGES.get(u["role"], (u["role"], "#95A5A6"))
                user_table_rows.append({
                    "Name": u["full_name"],
                    "Email": u["email"],
                    "Role": role_label,
                    "Joined": u["created_at"][:10],
                })
            st.dataframe(
                pd.DataFrame(user_table_rows),
                hide_index=True,
                width="stretch",
            )

            study_options = {f"{s['title']} ({s['protocol_id']})": s["id"] for s in studies}
            reviewer_options = {}
            for u in users:
                role_label, _ = ROLE_BADGES.get(u["role"], (u["role"], ""))
                reviewer_options[f"{u['full_name']} — {role_label} ({u['email']})"] = u["email"]

            section_options = list(SECTION_LABELS.keys())

            st.markdown("---")
            with st.form("assign_review_form"):
                sel_study = st.selectbox("📚 Select Study", list(study_options.keys()))
                sel_section = st.selectbox(
                    "📑 Select Section",
                    section_options,
                    format_func=lambda x: SECTION_LABELS.get(x, x),
                )
                sel_field = st.text_input(
                    "🔍 Specific Field (optional)",
                    placeholder="e.g., title, sample_size_justification, blinding",
                )
                sel_reviewer = st.selectbox("👤 Select Reviewer", list(reviewer_options.keys()))
                message = st.text_area(
                    "💬 Message to Reviewer (optional)",
                    placeholder="Please review the study design section for completeness...",
                )

                submitted = st.form_submit_button("🚀 Assign Reviewer", type="primary", width="stretch")
                if submitted:
                    payload = {
                        "study_id": study_options[sel_study],
                        "section": sel_section,
                        "field": sel_field if sel_field else None,
                        "reviewer_email": reviewer_options[sel_reviewer],
                        "message": message if message else None,
                    }
                    r = requests.post(
                        f"{API_BASE}/reviews/assign", json=payload,
                        headers=auth_headers(), timeout=10,
                    )
                    if r.status_code == 201:
                        st.success(
                            f"✅ Reviewer assigned! {sel_reviewer.split(' — ')[0]} will see "
                            f"a notification for **{SECTION_LABELS.get(sel_section, sel_section)}**."
                        )
                    else:
                        st.error(f"Failed: {r.json().get('detail', r.text)}")

            # Show existing reviews for studies
            st.markdown("---")
            st.markdown("**📊 Existing Reviews**")
            for s in studies[:5]:
                rev_resp = requests.get(
                    f"{API_BASE}/reviews/study/{s['id']}",
                    headers=auth_headers(), timeout=10,
                )
                if rev_resp.status_code == 200:
                    revs = rev_resp.json()
                    if revs:
                        with st.expander(f"📚 {s['title']} — {len(revs)} review{'s' if len(revs) != 1 else ''}"):
                            for rv in revs:
                                status_cls = rv["status"]
                                section_label = SECTION_LABELS.get(rv["section"], rv["section"])
                                st.markdown(f"""
                                <div style="display:flex; justify-content:space-between; align-items:center;
                                            padding:0.6rem 0; border-bottom:1px solid #E5E8EB;">
                                    <div>
                                        <strong>{section_label}</strong>
                                        {f" → {rv['field']}" if rv.get('field') else ""}
                                        — 👤 {rv['reviewer_name']} ({rv['assigned_to']})
                                        <br><span style="color:#7F8C8D; font-size:0.8rem;">
                                            Assigned by {rv['assigner_name']} · {rv['created_at'][:10]}
                                        </span>
                                        {f'<br><span style="font-size:0.85rem;">💬 {rv["comment"]}</span>' if rv.get('comment') else ''}
                                    </div>
                                    <span class="review-pill {status_cls}">{rv['status'].upper()}</span>
                                </div>
                                """, unsafe_allow_html=True)

        except requests.ConnectionError:
            st.error("Cannot reach the API.")


# ── Section Review Assignment Helper (used in builder steps) ──────────────────

def _render_section_reviewer_assign(section_key: str, study_id: str | None = None):
    """Render a compact reviewer assignment widget for a builder section."""
    if not study_id or not has_role("admin", "medical_writer"):
        return

    with st.expander("👥 Assign Reviewer for this section", expanded=False):
        try:
            users_resp = requests.get(f"{API_BASE}/auth/reviewers", headers=auth_headers(), timeout=5)
            if users_resp.status_code == 200:
                users = users_resp.json()
                if users:
                    reviewer_options = {}
                    for u in users:
                        role_label, _ = ROLE_BADGES.get(u["role"], (u["role"], ""))
                        reviewer_options[f"{u['full_name']} — {role_label} ({u['email']})"] = u["email"]
                    sel = st.selectbox("Reviewer", list(reviewer_options.keys()),
                                       key=f"sec_rev_{section_key}")
                    msg = st.text_input("Message", key=f"sec_msg_{section_key}",
                                        placeholder="Optional note for the reviewer...")
                    if st.button("Assign", key=f"sec_assign_{section_key}", type="primary"):
                        payload = {
                            "study_id": study_id,
                            "section": section_key,
                            "reviewer_email": reviewer_options[sel],
                            "message": msg if msg else None,
                        }
                        r = requests.post(f"{API_BASE}/reviews/assign", json=payload,
                                          headers=auth_headers(), timeout=10)
                        if r.status_code == 201:
                            st.success("Reviewer assigned!")
                        else:
                            st.error(f"Failed: {r.json().get('detail', r.text)}")
        except Exception:
            pass


# ── Upload & Parse Page ──────────────────────────────────────────────────────

def show_upload_parse():
    """Upload a PDF/DOCX or provide a URL to auto-fill protocol builder fields."""
    st.markdown("""
    <div class="main-header">
        <h1>📄 Upload & Parse Protocol</h1>
        <p>Upload a PDF / DOCX file or provide a URL to auto-extract protocol fields</p>
    </div>
    """, unsafe_allow_html=True)

    headers = {"Authorization": f"Bearer {st.session_state.auth_token}"}

    # --- Input method ---
    input_method = st.radio(
        "Input method",
        ["Upload file (PDF / DOCX)", "Enter URL"],
        horizontal=True,
        key="parse_input_method",
    )

    uploaded_file = None
    url_value = ""
    if input_method == "Upload file (PDF / DOCX)":
        uploaded_file = st.file_uploader(
            "Choose a protocol document",
            type=["pdf", "docx", "doc"],
            key="parse_file_uploader",
        )
    else:
        url_value = st.text_input(
            "Protocol URL",
            placeholder="https://example.com/protocol.pdf",
            key="parse_url_input",
        )

    st.markdown("---")

    # --- AI toggle ---
    col_toggle, col_model = st.columns([1, 1])
    with col_toggle:
        use_ai = st.toggle("🤖 Enable AI Parsing (LLM)", value=False, key="parse_ai_toggle")
    ai_key = ""
    ai_model = "gpt-4o-mini"
    if use_ai:
        with col_model:
            ai_model = st.selectbox(
                "Model",
                ["gpt-4o-mini", "gpt-4o", "gpt-4", "gpt-3.5-turbo"],
                key="parse_ai_model",
            )
        ai_key = st.text_input(
            "🔑 OpenAI API Key",
            type="password",
            placeholder="sk-...",
            key="parse_ai_key",
        )
        if not ai_key:
            st.info("Enter your OpenAI API key to enable AI-powered extraction.")

    st.markdown("---")

    # --- Extract button ---
    can_extract = (uploaded_file is not None) or (url_value.strip() != "")
    if use_ai and not ai_key:
        can_extract = False

    if st.button("🔍 Extract Fields", type="primary", disabled=not can_extract, width="stretch"):
        with st.spinner("Extracting protocol fields…"):
            try:
                if input_method == "Upload file (PDF / DOCX)" and uploaded_file:
                    files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)}
                    form_data = {"use_ai": str(use_ai).lower(), "model": ai_model}
                    if ai_key:
                        form_data["api_key"] = ai_key
                    resp = requests.post(f"{API_BASE}/upload/file", files=files, data=form_data, headers=headers, timeout=120)
                else:
                    json_body = {"url": url_value.strip(), "use_ai": use_ai, "model": ai_model}
                    if ai_key:
                        json_body["api_key"] = ai_key
                    resp = requests.post(f"{API_BASE}/upload/url", json=json_body, headers=headers, timeout=120)

                if resp.status_code == 200:
                    extracted = resp.json()
                    st.session_state["_parsed_data"] = extracted
                    st.success("Fields extracted successfully!")
                else:
                    detail = resp.json().get("detail", resp.text) if resp.headers.get("content-type", "").startswith("application/json") else resp.text
                    st.error(f"Extraction failed: {detail}")
            except requests.exceptions.RequestException as exc:
                st.error(f"Request error: {exc}")

    # --- Preview & Load ---
    if "_parsed_data" in st.session_state:
        parsed = st.session_state["_parsed_data"]

        st.markdown("### Extracted Fields Preview")

        # Show raw text preview
        if "_raw_text_preview" in parsed:
            with st.expander("📜 Raw Text Preview (first 2000 chars)"):
                st.text(parsed["_raw_text_preview"])

        # Identification
        ident = parsed.get("identification", {})
        if any(ident.values()):
            with st.expander("🏷️ Identification", expanded=True):
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown(f"**Title:** {ident.get('title', '')}")
                    st.markdown(f"**Protocol ID:** {ident.get('protocol_id', '')}")
                    st.markdown(f"**Phase:** {ident.get('phase', '')}")
                    st.markdown(f"**Sponsor:** {ident.get('sponsor', '')}")
                with c2:
                    st.markdown(f"**Short Title:** {ident.get('short_title', '')}")
                    st.markdown(f"**Version:** {ident.get('version', '')}")
                    st.markdown(f"**Indication:** {ident.get('indication', '')}")
                    st.markdown(f"**Study Type:** {ident.get('study_type', '')}")

        # Design
        design = parsed.get("design", {})
        if any(str(v) for v in design.values() if v):
            with st.expander("🔬 Study Design"):
                c1, c2 = st.columns(2)
                with c1:
                    st.markdown(f"**Randomization:** {design.get('randomization', '')}")
                    st.markdown(f"**Blinding:** {design.get('blinding', '')}")
                with c2:
                    st.markdown(f"**Arms:** {design.get('number_of_arms', '')}")
                    st.markdown(f"**Allocation:** {design.get('allocation_ratio', '')}")

        # Population
        pop = parsed.get("population", {})
        if any(str(v) for v in pop.values() if v):
            with st.expander("👥 Population"):
                st.markdown(f"**Description:** {pop.get('target_population_description', '')}")
                st.markdown(f"**Age:** {pop.get('min_age', '')} – {pop.get('max_age', '')} years")
                st.markdown(f"**Sample Size:** {pop.get('target_sample_size', '')}")
                criteria = pop.get("criteria", [])
                if criteria:
                    import pandas as pd
                    st.dataframe(pd.DataFrame(criteria), width="stretch")

        # Objectives
        oe = parsed.get("objectives_and_endpoints", {})
        objs = oe.get("objectives", [])
        eps = oe.get("endpoints", [])
        if objs or eps:
            with st.expander("🎯 Objectives & Endpoints"):
                if objs:
                    st.markdown("**Objectives:**")
                    for o in objs:
                        st.markdown(f"- *{o.get('type', '')}*: {o.get('description', '')}")
                if eps:
                    st.markdown("**Endpoints:**")
                    for e in eps:
                        st.markdown(f"- *{e.get('type', '')}*: {e.get('description', '')}")

        # Interventions
        intv = parsed.get("interventions", [])
        if intv:
            with st.expander("💊 Interventions"):
                for it in intv:
                    st.markdown(f"**{it.get('name', 'N/A')}** — {it.get('type', '')} | Dose: {it.get('dose', '')} | Route: {it.get('route', '')}")

        # Rationale
        rat = parsed.get("rationale", {})
        if any(rat.values()):
            with st.expander("📖 Rationale"):
                for k, v in rat.items():
                    if v:
                        st.markdown(f"**{k.replace('_', ' ').title()}:** {v}")

        # Statistics
        stats = parsed.get("statistical_considerations", {})
        if any(str(v) for v in stats.values() if v):
            with st.expander("📊 Statistical Considerations"):
                st.markdown(f"**Primary Analysis:** {stats.get('primary_analysis_method', '')}")
                st.markdown(f"**α:** {stats.get('significance_level', '')} | **Power:** {stats.get('power', '')}")

        # Safety
        safety = parsed.get("safety", {})
        if any(str(v) for v in safety.values() if v):
            with st.expander("🛡️ Safety"):
                st.markdown(f"**AE Reporting:** {safety.get('adverse_event_reporting', '')}")
                st.markdown(f"**DSMB:** {'Yes' if safety.get('data_safety_monitoring_board') else 'No'}")

        st.markdown("---")

        # Load into builder
        if st.button("✅ Load into Protocol Builder", type="primary", width="stretch"):
            cleaned = {k: v for k, v in parsed.items() if not k.startswith("_")}
            st.session_state.study_data = cleaned

            # Sync list-based session vars used by builder steps
            oe_data = cleaned.get("objectives_and_endpoints", {})
            st.session_state["objectives_list"] = oe_data.get("objectives", [])
            st.session_state["endpoints_list"] = oe_data.get("endpoints", [])
            st.session_state["criteria_list"] = cleaned.get("population", {}).get("criteria", [])
            st.session_state["interventions_list"] = cleaned.get("interventions", [])
            design_data = cleaned.get("design", {})
            st.session_state["arms_list"] = design_data.get("arms", [])
            st.session_state["epochs_list"] = design_data.get("epochs", [])
            st.session_state["cells_list"] = design_data.get("study_cells", [])

            # Clear parsed cache
            del st.session_state["_parsed_data"]

            st.session_state.page = "protocol"
            st.session_state.step = 0
            st.success("Fields loaded into Protocol Builder! Redirecting…")
            st.rerun()


# ── Router ────────────────────────────────────────────────────────────────────

STEP_HANDLERS = [
    step_identification,
    step_rationale,
    step_objectives,
    step_design,
    step_schedule,
    step_population,
    step_interventions,
    step_statistics,
    step_safety,
    step_review,
]

# ── Main App Logic ───────────────────────────────────────────────────────────

if not is_logged_in():
    show_login()
else:
    show_sidebar()

    page = st.session_state.page

    if page == "dashboard":
        show_dashboard()
    elif page == "admin":
        show_admin()
    elif page == "profile":
        show_profile()
    elif page == "compare":
        show_compare()
    elif page == "reviews":
        show_reviews()
    elif page == "upload":
        show_upload_parse()
    else:
        # Protocol Builder
        st.markdown("""
        <div class="main-header">
            <h1>📝 Clinical Protocol Generation Tool</h1>
            <p>ICH M11 compliant · SPIRIT validated · USDM graph model</p>
        </div>
        """, unsafe_allow_html=True)
        STEP_HANDLERS[st.session_state.step]()
