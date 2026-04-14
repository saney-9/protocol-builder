"""Document Parser Service — extracts protocol fields from uploaded documents.

Supports PDF, DOCX, and URL inputs.  Two extraction modes:
  1. Regex-based (default) — pattern matching for common protocol fields.
  2. LLM-based (opt-in) — sends extracted text to an OpenAI-compatible model.
"""

import io
import re
from typing import Optional

import pdfplumber
import requests
from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from loguru import logger


# ---------------------------------------------------------------------------
# Text Extraction
# ---------------------------------------------------------------------------

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from a PDF file."""
    text_parts: list[str] = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts)


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract text from a DOCX file."""
    doc = DocxDocument(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in doc.paragraphs if p.text.strip())


def extract_text_from_url(url: str) -> str:
    """Fetch a URL and extract readable text."""
    resp = requests.get(url, timeout=30, headers={"User-Agent": "ProtocolParser/1.0"})
    resp.raise_for_status()
    content_type = resp.headers.get("Content-Type", "")
    if "pdf" in content_type:
        return extract_text_from_pdf(resp.content)
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)


def extract_text(file_bytes: Optional[bytes], filename: Optional[str], url: Optional[str]) -> str:
    """Route to the correct extractor based on input."""
    if url:
        return extract_text_from_url(url)
    if file_bytes and filename:
        ext = filename.rsplit(".", 1)[-1].lower()
        if ext == "pdf":
            return extract_text_from_pdf(file_bytes)
        if ext in ("docx", "doc"):
            return extract_text_from_docx(file_bytes)
        raise ValueError(f"Unsupported file type: .{ext}")
    raise ValueError("Provide either a file or a URL.")


# ---------------------------------------------------------------------------
# Section Splitting
# ---------------------------------------------------------------------------

_SECTION_HEADING_RE = re.compile(
    r"(?:^|\n)\s*(?:\d+\.?\s*)"
    r"(TITLE PAGE|PROTOCOL SUMMARY|SYNOPSIS|TABLE OF CONTENTS"
    r"|INTRODUCTION|BACKGROUND|RATIONALE|STUDY RATIONALE"
    r"|OBJECTIVES?|ENDPOINTS?"
    r"|STUDY DESIGN|TRIAL DESIGN|OVERALL DESIGN|INVESTIGATIONAL PLAN"
    r"|STUDY POPULATION|ELIGIBILITY|INCLUSION|EXCLUSION"
    r"|INTERVENTION|TREATMENTS?|INVESTIGATIONAL PRODUCT"
    r"|STATISTICAL|ANALYSIS|SAMPLE SIZE"
    r"|SAFETY|ADVERSE EVENT|SERIOUS ADVERSE EVENT"
    r"|DATA MONITORING|DSMB|DATA SAFETY"
    r"|REGULATORY|ETHICS|INFORMED CONSENT"
    r"|ADMINISTRATIVE|REFERENCES|APPENDIX)",
    re.IGNORECASE,
)


def split_sections(text: str) -> dict[str, str]:
    """Split text into labelled sections using heading patterns."""
    matches = list(_SECTION_HEADING_RE.finditer(text))
    if not matches:
        return {"full_text": text}
    sections: dict[str, str] = {}
    for i, m in enumerate(matches):
        heading = m.group(1).strip().upper()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        sections[heading] = text[start:end].strip()
    return sections


# ---------------------------------------------------------------------------
# Regex Field Extraction
# ---------------------------------------------------------------------------

def _first_match(text: str, *patterns: str) -> Optional[str]:
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE | re.DOTALL)
        if m:
            return m.group(1).strip()
    return None


def _extract_criteria(text: str) -> list[dict]:
    criteria: list[dict] = []
    inc_block = _first_match(text, r"inclusion\s*criteria[:\s]*(.*?)(?:exclusion|$)")
    exc_block = _first_match(text, r"exclusion\s*criteria[:\s]*(.*?)(?:$|\n\s*\d+\.)")
    for block, ctype in [(inc_block, "Inclusion"), (exc_block, "Exclusion")]:
        if not block:
            continue
        for line in re.split(r"\n\s*[\-•\d]+[\.\)]\s*", block):
            line = line.strip()
            if len(line) > 10:
                criteria.append({"type": ctype, "description": line, "category": "General"})
    return criteria


def extract_fields_regex(text: str, sections: dict[str, str]) -> dict:
    """Extract as many protocol fields as possible using regex."""
    data: dict = {}
    full = text

    # ---- Identification ----
    ident: dict = {}
    ident["title"] = (
        _first_match(full, r"(?:protocol\s+title|study\s+title)[:\s]*(.+?)(?:\n|$)")
        or _first_match(full, r"^(.+?)(?:\n)", )  # fallback: first line
        or ""
    )
    ident["short_title"] = _first_match(full, r"short\s+title[:\s]*(.+?)(?:\n|$)") or ""
    ident["protocol_id"] = (
        _first_match(full, r"protocol\s*(?:number|id|no\.?)[:\s]*([\w\-]+)")
        or ""
    )
    ident["version"] = _first_match(full, r"(?:protocol\s+)?version[:\s]*([\d\.]+)") or ""
    ident["version_date"] = _first_match(full, r"(?:version\s+)?date[:\s]*(\d{1,2}[\-/]\w+[\-/]\d{2,4})") or ""
    ident["sponsor"] = _first_match(full, r"sponsor[:\s]*(.+?)(?:\n|$)") or ""
    phase_match = _first_match(full, r"(phase\s*(?:i{1,3}v?|[1-4])(?:/(?:i{1,3}v?|[1-4]))?)", )
    ident["phase"] = _normalise_phase(phase_match) if phase_match else ""
    ident["study_type"] = (
        "Interventional" if re.search(r"interventional|treatment|drug|biologic", full, re.I)
        else "Observational" if re.search(r"observational", full, re.I)
        else ""
    )
    ident["therapeutic_area"] = _first_match(full, r"therapeutic\s+area[:\s]*(.+?)(?:\n|$)") or ""
    ident["indication"] = (
        _first_match(full, r"indication[:\s]*(.+?)(?:\n|$)")
        or _first_match(full, r"(?:patients?\s+with|diagnosis\s+of)\s+(.+?)(?:\.|,|\n)")
        or ""
    )
    data["identification"] = ident

    # ---- Rationale ----
    rationale_text = sections.get("RATIONALE", sections.get("BACKGROUND", sections.get("INTRODUCTION", "")))
    data["rationale"] = {
        "disease_background": _first_match(rationale_text, r"(.{30,300})") or "",
        "current_treatment": _first_match(rationale_text, r"(?:current|standard)[\s\w]*treatment[:\s]*(.+?)(?:\.|$)") or "",
        "unmet_need": _first_match(rationale_text, r"unmet\s+(?:medical\s+)?need[:\s]*(.+?)(?:\.|$)") or "",
        "mechanism_of_action": _first_match(full, r"mechanism\s+of\s+action[:\s]*(.+?)(?:\.|$)") or "",
        "prior_studies_summary": "",
        "study_rationale": _first_match(rationale_text, r"(?:study\s+)?rationale[:\s]*(.+?)(?:\n|$)") or "",
    }

    # ---- Objectives & Endpoints ----
    objs: list[dict] = []
    ep: list[dict] = []
    obj_text = sections.get("OBJECTIVES", sections.get("OBJECTIVE", ""))
    for otype in ("primary", "secondary", "exploratory"):
        m = _first_match(obj_text or full, rf"{otype}\s+objective[:\s]*(.+?)(?:\n|$)")
        if m:
            objs.append({"type": otype.capitalize(), "description": m})
    ep_text = sections.get("ENDPOINTS", sections.get("ENDPOINT", obj_text))
    for etype in ("primary", "secondary", "exploratory", "safety"):
        m = _first_match(ep_text or full, rf"{etype}\s+endpoint[:\s]*(.+?)(?:\n|$)")
        if m:
            ep.append({"type": etype.capitalize(), "description": m, "measurement": "", "timepoint": ""})
    data["objectives_and_endpoints"] = {"objectives": objs, "endpoints": ep}

    # ---- Design ----
    design: dict = {}
    design["randomization"] = _detect_choice(full, {
        "Stratified": r"stratified\s+random",
        "Block": r"block\s+random",
        "Simple": r"simple\s+random",
        "Adaptive": r"adaptive\s+random",
        "None": r"non[\s\-]?random|single[\s\-]?arm",
    })
    design["blinding"] = _detect_choice(full, {
        "Double-blind": r"double[\s\-]?blind",
        "Single-blind": r"single[\s\-]?blind",
        "Triple-blind": r"triple[\s\-]?blind",
        "Open-label": r"open[\s\-]?label",
    })
    design["allocation_ratio"] = _first_match(full, r"allocation\s+ratio[:\s]*([\d:]+)") or "1:1"
    arms_n = _first_match(full, r"(\d+)\s*(?:treatment\s+)?arms?")
    design["number_of_arms"] = int(arms_n) if arms_n else 2
    dur = _first_match(full, r"(?:study|total)\s+duration[:\s]*(\d+)\s*(days?|weeks?|months?|years?)")
    if dur:
        design["study_duration"] = int(_first_match(full, r"(?:study|total)\s+duration[:\s]*(\d+)") or "0")
        design["duration_unit"] = (dur.split()[-1] if " " in dur else "Months").capitalize().rstrip("s") + "s"
    else:
        design["study_duration"] = 0
        design["duration_unit"] = "Months"
    design["treatment_duration"] = None
    design["treatment_duration_unit"] = None
    design["follow_up_duration"] = None
    design["follow_up_duration_unit"] = None
    design["adaptive_design"] = bool(re.search(r"adaptive\s+design", full, re.I))
    design["adaptive_design_details"] = ""
    design["arms"] = []
    design["epochs"] = []
    design["study_cells"] = []
    data["design"] = design

    # ---- Population ----
    pop: dict = {}
    pop["target_population_description"] = (
        _first_match(full, r"(?:target|study)\s+population[:\s]*(.+?)(?:\.|$)") or ""
    )
    min_age = _first_match(full, r"(?:age|≥|>=)\s*(\d+)\s*years")
    pop["min_age"] = int(min_age) if min_age else 18
    max_age = _first_match(full, r"(?:age|≤|<=)\s*(\d+)\s*years")
    pop["max_age"] = int(max_age) if max_age else 99
    pop["sex"] = (
        "Male" if re.search(r"\bmale\s+(?:only|patients)", full, re.I) else
        "Female" if re.search(r"\bfemale\s+(?:only|patients)", full, re.I) else
        "All"
    )
    sample = _first_match(full, r"(?:sample\s+size|approximately|enroll)\s*[:\s]*(\d+)\s*(?:patients|subjects|participants)?")
    pop["target_sample_size"] = int(sample) if sample else 0
    pop["criteria"] = _extract_criteria(full)
    data["population"] = pop

    # ---- Interventions ----
    interventions: list[dict] = []
    int_text = sections.get("INTERVENTION", sections.get("INVESTIGATIONAL PRODUCT", sections.get("TREATMENTS", "")))
    drug_name = _first_match(int_text or full, r"(?:investigational\s+product|study\s+drug)[:\s]*(.+?)(?:\n|$)")
    if drug_name:
        dose = _first_match(int_text or full, r"dose[:\s]*(.+?)(?:\n|$)") or ""
        route = _first_match(int_text or full, r"route[:\s]*(.+?)(?:\n|$)") or ""
        freq = _first_match(int_text or full, r"(?:frequency|regimen|schedule)[:\s]*(.+?)(?:\n|$)") or ""
        interventions.append({
            "name": drug_name,
            "type": "Drug",
            "description": "",
            "dose": dose,
            "route": route.capitalize() if route else "",
            "frequency": freq,
            "duration": "",
        })
    data["interventions"] = interventions

    # ---- Statistics ----
    stat: dict = {}
    stat["sample_size_justification"] = (
        _first_match(full, r"sample\s+size\s+(?:justification|calculation|determination)[:\s]*(.+?)(?:\n\n|$)") or ""
    )
    stat["primary_analysis_method"] = (
        _first_match(full, r"primary\s+(?:analysis|statistical)\s+(?:method|approach)[:\s]*(.+?)(?:\n|$)") or ""
    )
    alpha = _first_match(full, r"(?:significance|alpha)[:\s]*(0\.\d+)")
    stat["significance_level"] = float(alpha) if alpha else 0.05
    power = _first_match(full, r"(?:power|1\s*-\s*β)[:\s]*(0\.\d+)")
    stat["power"] = float(power) if power else 0.80
    stat["interim_analysis"] = bool(re.search(r"interim\s+analysis", full, re.I))
    stat["interim_analysis_details"] = ""
    stat["missing_data_handling"] = ""
    data["statistical_considerations"] = stat

    # ---- Safety ----
    safety_text = sections.get("SAFETY", sections.get("ADVERSE EVENT", ""))
    data["safety"] = {
        "adverse_event_reporting": _first_match(safety_text or full, r"adverse\s+event\s+(?:reporting|monitoring)[:\s]*(.+?)(?:\n\n|$)") or "",
        "serious_adverse_event_process": "",
        "data_safety_monitoring_board": bool(re.search(r"DSMB|data\s+safety\s+monitoring", full, re.I)),
        "dsmb_details": "",
        "stopping_rules": _first_match(full, r"stopping\s+rul(?:e|es)[:\s]*(.+?)(?:\n\n|$)") or "",
    }

    return data


# ---------------------------------------------------------------------------
# LLM Field Extraction
# ---------------------------------------------------------------------------

_LLM_SYSTEM_PROMPT = """You are a clinical protocol data-extraction assistant.
Given the full text of a clinical trial protocol, extract all possible fields into
JSON matching the schema below.  Return ONLY valid JSON, no commentary.

Schema:
{
  "identification": { "title":"", "short_title":"", "protocol_id":"", "version":"",
      "version_date":"", "sponsor":"", "phase":"", "study_type":"", "therapeutic_area":"",
      "indication":"" },
  "rationale": { "disease_background":"", "current_treatment":"", "unmet_need":"",
      "mechanism_of_action":"", "prior_studies_summary":"", "study_rationale":"" },
  "objectives_and_endpoints": {
      "objectives": [ {"type":"Primary|Secondary|Exploratory","description":""} ],
      "endpoints": [ {"type":"Primary|Secondary|Exploratory|Safety","description":"",
                       "measurement":"","timepoint":""} ] },
  "design": { "randomization":"None|Simple|Block|Stratified|Adaptive",
      "blinding":"Open-label|Single-blind|Double-blind|Triple-blind",
      "allocation_ratio":"1:1", "number_of_arms":2,
      "study_duration":0, "duration_unit":"Months",
      "treatment_duration":null, "treatment_duration_unit":null,
      "follow_up_duration":null, "follow_up_duration_unit":null,
      "adaptive_design":false, "adaptive_design_details":"",
      "arms":[], "epochs":[], "study_cells":[] },
  "population": { "target_population_description":"", "min_age":18, "max_age":99,
      "sex":"All", "target_sample_size":0,
      "criteria": [ {"type":"Inclusion|Exclusion","description":"","category":""} ] },
  "interventions": [ {"name":"","type":"Drug","description":"","dose":"","route":"",
                       "frequency":"","duration":""} ],
  "statistical_considerations": { "sample_size_justification":"",
      "primary_analysis_method":"", "significance_level":0.05, "power":0.80,
      "interim_analysis":false, "interim_analysis_details":"", "missing_data_handling":"" },
  "safety": { "adverse_event_reporting":"", "serious_adverse_event_process":"",
      "data_safety_monitoring_board":false, "dsmb_details":"", "stopping_rules":"" }
}"""


def extract_fields_llm(text: str, api_key: str, model: str = "gpt-4o-mini") -> dict:
    """Send extracted text to an OpenAI-compatible LLM and parse the JSON response."""
    import json
    from openai import OpenAI

    client = OpenAI(api_key=api_key)
    # Truncate to ~120k chars to stay within token limits
    truncated = text[:120_000]

    logger.info(f"Calling LLM ({model}) for field extraction ({len(truncated)} chars)…")
    response = client.chat.completions.create(
        model=model,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _LLM_SYSTEM_PROMPT},
            {"role": "user", "content": f"Extract all fields from this protocol:\n\n{truncated}"},
        ],
        temperature=0.1,
    )
    raw = response.choices[0].message.content
    return json.loads(raw)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalise_phase(raw: str) -> str:
    mapping = {
        "1": "Phase I", "i": "Phase I",
        "2": "Phase II", "ii": "Phase II",
        "3": "Phase III", "iii": "Phase III",
        "4": "Phase IV", "iv": "Phase IV",
        "1/2": "Phase I/II", "i/ii": "Phase I/II",
        "2/3": "Phase II/III", "ii/iii": "Phase II/III",
        "3/4": "Phase III/IV", "iii/iv": "Phase III/IV",
    }
    cleaned = re.sub(r"phase\s*", "", raw, flags=re.I).strip().lower()
    return mapping.get(cleaned, raw.title())


def _detect_choice(text: str, options: dict[str, str]) -> str:
    for label, pattern in options.items():
        if re.search(pattern, text, re.I):
            return label
    return ""
