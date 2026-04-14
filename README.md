# Clinical Protocol Generation Tool

A modern, intelligent platform that transforms clinical trial protocol authoring into a structured, automated, and compliance-driven workflow.

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Vision & Objectives](#vision--objectives)
- [Key Features](#key-features)
- [System Architecture](#system-architecture)
- [Standards & Compliance](#standards--compliance)
- [Protocol Structure](#protocol-structure)
- [Competitive Landscape](#competitive-landscape)
- [Implementation Roadmap](#implementation-roadmap)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Risks & Considerations](#risks--considerations)
- [Success Metrics](#success-metrics)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

Clinical trial protocols are comprehensive documents that describe the rationale, objectives, design, methodology, statistical considerations, and operational details of a clinical study. They serve as the blueprint for trial execution, guiding all stakeholders including sponsors, investigators, ethics committees, and regulatory authorities.

This tool enables the **rapid generation of structured, high-quality clinical trial protocols** by converting structured study inputs into complete first drafts — standardizing content, embedding regulatory intelligence, and enhancing writer productivity.

**Scope:**
- Interventional clinical trials (Phase I–IV)
- Pharmaceuticals, Biologics, and Medical Devices
- Structured protocol generation based on standard frameworks

---

## Problem Statement

Current protocol development processes suffer from:

| Challenge | Impact |
|---|---|
| **Time-Intensive Development** | Weeks to months due to multiple stakeholders, iterative revisions, manual drafting |
| **Lack of Standardization** | Different teams use different templates; quality depends on individual expertise |
| **Compliance Complexity** | Evolving regulatory expectations make completeness and consistency difficult |
| **Knowledge Silos** | Critical knowledge resides in previous protocols and individual experience |
| **Limited Automation** | Manual document creation, poor integration with downstream systems |

---

## Vision & Objectives

### Vision
Develop a next-generation clinical protocol authoring platform that enables rapid, consistent, and compliant generation of clinical trial protocols through structured data, automation, and intelligent assistance.

### Strategic Objectives

1. **Automate Protocol Drafting** — Generate protocol drafts from structured inputs, minimizing repetitive writing
2. **Standardize Content & Structure** — Enforce consistent formatting, terminology, and section ordering
3. **Regulatory Compliance by Design** — Embed alignment with protocol structure standards and content completeness requirements
4. **Enhance Writer Productivity** — Let clinical writers focus on scientific reasoning and refinement
5. **Enable Structured, Reusable Study Data** — Transform protocols from static documents into reusable data assets

---

## Key Features

### Input Layer (User Interaction)
- **Guided forms** with controlled vocabularies (dropdowns, predefined values)
- **Conditional logic** — fields change dynamically based on study type
- **Structured input categories:**
  - Study metadata (title, protocol ID, phase, sponsor)
  - Scientific rationale (disease background, mechanism of action, prior studies)
  - Objectives & endpoints (primary/secondary)
  - Study design (randomization, blinding, arms, duration)
  - Population (inclusion/exclusion criteria, sample size)
  - Intervention (drug/device details, dosage, administration)
  - Statistical inputs

### Processing Layer (Core Logic)
- **Template mapping** — each input maps to a predefined protocol section
- **Rule-based generation** — logical rules generate standard text from inputs
- **AI-assisted expansion** — converts short inputs into detailed, scientifically appropriate narratives
- **Validation engine** — ensures all required fields and sections are completed

### Output Layer (Document Generation)
- Fully structured clinical protocol draft
- Standardized formatting following ICH M11
- Editable Word document export
- Section-wise organization, clearly labeled and logically ordered

### Compliance Validation Engine
- Checklist-based validation (SPIRIT-aligned)
- Identification of missing sections
- Compliance scoring
- Real-time completeness tracking

### Data Management
- Structured data model (USDM-based)
- Reusable study components
- Traceability and audit support

---

## System Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      FRONTEND                           │
│         Guided forms · Dynamic validation               │
│         WHO Dataset + SPIRIT input standards             │
└─────────────────┬───────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────┐
│                      BACKEND                            │
│            Business logic · Processing engine           │
│                    CeSHarP layer                        │
└──────┬──────────────────────────────────┬───────────────┘
       │                                  │
┌──────▼──────────┐            ┌──────────▼──────────────┐
│   DATA LAYER    │            │   TEMPLATE ENGINE       │
│  USDM + SDTM   │            │   ICH M11 structure     │
│  Structured     │            │   Protocol formatting   │
│  study model    │            │   Section layout        │
└─────────────────┘            └─────────────────────────┘
       │                                  │
┌──────▼──────────┐            ┌──────────▼──────────────┐
│ VALIDATION      │            │   AI MODULE             │
│ SPIRIT          │            │   Text generation       │
│ Checklist       │            │   Narrative refinement  │
│ Completeness    │            │   Smart suggestions     │
└─────────────────┘            └─────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────┐
│                 DOCUMENT GENERATOR                      │
│          Editable Word export · ICH M11 format          │
└─────────────────────────────────────────────────────────┘
                  │
┌─────────────────▼───────────────────────────────────────┐
│            INTEGRATION LAYER (Future)                   │
│       HL7 FHIR · ODM · CTMS · EDC · Define-XML         │
└─────────────────────────────────────────────────────────┘
```

---

## Standards & Compliance

### Core Standards

| Standard | Type | Role in Tool | Implementation Layer |
|---|---|---|---|
| **USDM** | Data Model | Core backend structured study model | Data Layer |
| **CeSHarP** | Data Exchange | Data structuring + interoperability | Processing / API Layer |
| **SPIRIT** | Checklist/Guideline | Completeness validation engine | Validation Layer |
| **ICH M11** | Regulatory Template | Document generation backbone & section layout | Output / Template Engine |

### Additional Standards

| Standard | Purpose | Tool Usage |
|---|---|---|
| CDISC SDTM | Clinical data tabulation | Align endpoints/data structure |
| CDISC ADaM | Analysis datasets | Link protocol → analysis |
| CDISC ODM | Study metadata & forms | Integration with EDC |
| CDISC Define-XML | Dataset definitions | Traceability / export |
| HL7 FHIR | Healthcare data exchange | External integrations |
| TransCelerate Templates | Standard protocol templates | Template reference |
| WHO Trial Registration | Trial registration fields | Input validation |
| ISO 14155 | Medical device trials | Extend scope for devices |
| CONSORT | Trial reporting guideline | Endpoint design consistency |

### Standards Architecture Mapping

| Layer | Standards Used |
|---|---|
| Input Layer | WHO Dataset, SPIRIT |
| Data Layer | USDM, SDTM |
| Processing Layer | CeSHarP |
| Validation Layer | SPIRIT |
| Output Layer | ICH M11 |
| Integration Layer | HL7 FHIR, ODM |
| Submission Layer | Define-XML |

---

## Protocol Structure

A generated clinical protocol includes the following key sections:

1. **Title and Synopsis** — High-level summary of the study
2. **Background and Rationale** — Scientific justification
3. **Objectives** — Primary and secondary goals
4. **Study Design** — Structure and methodology
5. **Study Population** — Inclusion and exclusion criteria
6. **Interventions** — Treatments and procedures
7. **Endpoints** — Measurable outcomes
8. **Schedule of Activities** — Timeline of visits
9. **Statistical Analysis** — Methods for data evaluation
10. **Safety Monitoring** — Risk management
11. **Administrative Information** — Governance and approvals

### Protocol Lifecycle

```
Concept → Drafting → Review → Approval → Execution → Amendment → Finalization
```

### Supported Trial Types
- Interventional Studies
- Randomized Controlled Trials
- Adaptive Trials
- Phase I–IV Trials

---

## Competitive Landscape

| Competitor | Category | Strengths | Weaknesses |
|---|---|---|---|
| **Clinion eProtocol** | AI-powered generator | High automation, fast drafts, modern UI | AI reliability concerns, input-dependent quality |
| **Docuvera** | Structured content platform | High consistency, strong compliance, reusable components | Not protocol-specific, steep learning curve |
| **CARA Life Sciences** | Data-to-document platform | Strong integration, enterprise-ready | Limited flexibility, less AI intelligence |
| **Protocol Builder (Teton)** | Template-based authoring | Easy to use, good for beginners | Limited automation, minimal AI |
| **Protocol Builder 2.0** | Hybrid (AI + template) | Combines structure and automation | Still evolving, limited enterprise features |
| **TrialWiz / PRACTIHC** | Academic tools | Strong conceptual framework | Not production-ready, low adoption |

### Feature Comparison

| Feature | Our Tool (Target) | Clinion | Docuvera | CARA | PB 1.0 | PB 2.0 |
|---|---|---|---|---|---|---|
| AI Content Generation | **High** | High | Medium | Low | None | Medium |
| Template-Based Authoring | **Yes** | Yes | Yes | Yes | Yes | Yes |
| Structured Content Reuse | **High** | Low | High | High | Low | Medium |
| Regulatory Compliance | **High** | Medium | High | High | Medium | Medium |
| Real-time Collaboration | **Yes** | Yes | Yes | Yes | Yes | Limited |
| System Integration | **High** | Medium | High | High | Low | Low |
| Ease of Use | **High** | Medium | Low | Medium | High | Medium |
| Customization | **High** | Medium | High | Low | Medium | Medium |

---

## Implementation Roadmap

### Phase 1: Minimum Viable Product (MVP)
- Static protocol template (ICH M11 aligned)
- Basic guided input form
- Rule-based content generation
- SPIRIT-based completeness validation
- Word document export
- **Goal:** Demonstrate feasibility and usability

### Phase 2: Intelligent Automation
- AI-generated narrative sections
- Smart suggestions (endpoints, criteria)
- Reusable content modules
- Enhanced template library

### Phase 3: Advanced Capabilities
- Compliance scoring system
- Version control and audit tracking
- Multi-user collaboration
- Integration with external systems (CTMS, EDC, HL7 FHIR)
- Predictive insights for study design

---

## Tech Stack (MVP — Implemented)

| Layer | Technology | Purpose |
|---|---|---|
| **Backend API** | Python 3.12 + FastAPI | REST API, request validation, routing |
| **Graph Database** | Neo4j 5 (Community) | USDM-based study data graph storage |
| **Data Models** | Pydantic v2 | Type-safe input/output validation |
| **Frontend** | Streamlit | Interactive multi-step form wizard |
| **Document Generation** | python-docx + fpdf2 | Formatted Word & PDF document export |
| **Authentication** | JWT (python-jose) + bcrypt | Role-based access control |
| **Validation** | Custom SPIRIT engine | Checklist-based completeness scoring |
| **Logging** | Loguru | Structured application logging |
| **Testing** | Pytest | Unit and integration tests |
| **Dependency Mgmt** | Poetry | Lock file, virtual env, packaging |
| **Infrastructure** | Docker Compose | Full-stack orchestration (Neo4j + Backend + Frontend) |

---

## Project Structure

```
project/
├── app/
│   ├── __init__.py
│   ├── main.py                         # FastAPI entry point, lifespan, CORS
│   ├── config.py                       # Pydantic-settings configuration
│   ├── api/
│   │   └── routes/
│   │       ├── auth.py                 # Authentication & user management
│   │       ├── study.py                # Study CRUD + validation endpoints
│   │       ├── protocol.py             # Protocol generation + export endpoints
│   │       ├── review.py               # Review/collaboration endpoints
│   │       └── ai.py                   # AI content generation endpoints
│   ├── core/
│   │   ├── database.py                 # Neo4j connection manager + schema init
│   │   └── exceptions.py               # Custom exception hierarchy
│   ├── models/
│   │   ├── study.py                    # USDM-aligned Pydantic input models
│   │   ├── protocol.py                 # Protocol document/section models
│   │   └── validation.py               # SPIRIT validation result models
│   ├── services/
│   │   ├── auth_service.py             # JWT auth, user CRUD, password mgmt
│   │   ├── study_service.py            # Graph CRUD (Neo4j Cypher queries)
│   │   ├── protocol_generator.py       # Rule-based ICH M11 content generation
│   │   ├── template_engine.py          # ICH M11 section orchestration
│   │   ├── validation_engine.py        # SPIRIT checklist validation
│   │   ├── review_service.py           # Review assignment & approval workflow
│   │   ├── document_export.py          # Word document generation (python-docx)
│   │   ├── pdf_export.py               # PDF document generation (fpdf2)
│   │   └── ai_service.py               # AI content generation service
│   └── templates/
│       ├── ich_m11.py                  # 19 ICH M11 section definitions
│       └── spirit_checklist.py         # 33 SPIRIT checklist items
├── frontend/
│   └── app.py                          # Streamlit multi-step UI
├── tests/
│   ├── conftest.py                     # Shared fixtures (sample study data)
│   ├── test_models.py                  # Data model validation tests
│   ├── test_protocol_generator.py      # Protocol generation tests
│   ├── test_validation.py              # SPIRIT validation tests
│   └── test_document_export.py         # Word export tests
├── docker-compose.yml                  # Full-stack: Neo4j + Backend + Frontend
├── Dockerfile                          # Application container image
├── pyproject.toml                      # Poetry project config & dependencies
├── poetry.lock                         # Locked dependency versions
├── LICENSE                             # MIT License
└── README.md
```

---

## Getting Started

### Prerequisites
- Python 3.12+
- [Poetry](https://python-poetry.org/) (dependency management)
- Docker & Docker Compose (for Neo4j)

### 1. Setup Python Environment (Poetry)
```bash
cd project

# Install dependencies and create virtual environment
poetry install

# Activate the Poetry shell
poetry shell
```

### 2. Start Neo4j Database
```bash
# Start Neo4j only (for local development)
docker-compose up neo4j -d

# Verify Neo4j is running (browser UI at http://localhost:7474)
# Default credentials: neo4j / protocol_writer_2024
```

### Or: Run Entire Stack with Docker Compose
```bash
# Start all services (Neo4j + Backend + Frontend)
docker-compose up -d

# Backend API:  http://localhost:8000/docs
# Frontend UI:  http://localhost:8501
# Neo4j Browser: http://localhost:7474
```

### 3. Configure Environment
```bash
# Copy and edit environment variables
cp .env.example .env
# Edit .env if you changed Neo4j credentials
```

### 4. Start the Backend API
```bash
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# API docs available at: http://localhost:8000/docs
# Health check: http://localhost:8000/health
```

### 5. Start the Streamlit Frontend
```bash
# In a separate terminal
poetry run streamlit run frontend/app.py

# Opens at: http://localhost:8501
```

### 6. Run Tests
```bash
poetry run pytest tests/ -v

# 31 tests covering models, generation, validation, and export
```

### API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/auth/login` | Authenticate and get JWT token |
| `POST` | `/api/v1/auth/register` | Register new user (admin only) |
| `GET` | `/api/v1/auth/me` | Get current user profile |
| `GET` | `/api/v1/auth/users` | List all users (admin only) |
| `GET` | `/api/v1/auth/reviewers` | List all users (any authenticated) |
| `POST` | `/api/v1/auth/change-password` | Change current user's password |
| `PUT` | `/api/v1/auth/profile` | Update user profile |
| `POST` | `/api/v1/studies/` | Create a new study (saves to Neo4j graph) |
| `GET` | `/api/v1/studies/` | List all studies (with pagination) |
| `GET` | `/api/v1/studies/{id}` | Get full study data |
| `PUT` | `/api/v1/studies/{id}` | Update an existing study |
| `DELETE` | `/api/v1/studies/{id}` | Delete a study |
| `POST` | `/api/v1/studies/validate` | Validate study input (SPIRIT checklist) |
| `POST` | `/api/v1/protocol/generate/{id}` | Generate protocol from saved study |
| `POST` | `/api/v1/protocol/generate-from-input` | Generate protocol from input data |
| `POST` | `/api/v1/protocol/export/{id}` | Export protocol as Word document |
| `POST` | `/api/v1/protocol/export-from-input` | Export from input data directly |
| `POST` | `/api/v1/protocol/pdf-from-input` | Export protocol as PDF |
| `POST` | `/api/v1/protocol/usdm-export-from-input` | Export USDM 3.0 JSON |
| `POST` | `/api/v1/reviews/assign` | Assign reviewer to study section |
| `GET` | `/api/v1/reviews/study/{id}` | List reviews for a study |
| `GET` | `/api/v1/reviews/notifications` | Get pending reviews for current user |
| `GET` | `/api/v1/reviews/notifications/count` | Get pending review count |
| `GET` | `/api/v1/reviews/my-reviews` | Get all reviews assigned to user |
| `POST` | `/api/v1/reviews/{id}/approve` | Approve a review |
| `POST` | `/api/v1/reviews/{id}/reject` | Reject a review |

### USDM Graph Model (Neo4j)

Study data is stored as an interconnected graph:

```
(Study)
  ├──[:HAS_RATIONALE]──>(Rationale)
  ├──[:HAS_DESIGN]──>(StudyDesign)──[:HAS_ARM]──>(StudyArm)
  ├──[:HAS_OBJECTIVE]──>(StudyObjective)
  ├──[:HAS_ENDPOINT]──>(StudyEndpoint)
  ├──[:HAS_POPULATION]──>(StudyPopulation)──[:HAS_CRITERION]──>(EligibilityCriterion)
  ├──[:HAS_INTERVENTION]──>(StudyIntervention)
  ├──[:HAS_STATISTICAL_PLAN]──>(StatisticalPlan)
  ├──[:HAS_SAFETY_PLAN]──>(SafetyPlan)
  └──[:HAS_EPOCH]──>(StudyEpoch)──[:HAS_ENCOUNTER]──>(Encounter)──[:HAS_ACTIVITY]──>(Activity)

(User)
(Review) ── section-level review assignments with status tracking
```

---

## Risks & Considerations

| Risk | Mitigation |
|---|---|
| **Regulatory Risk** — Generated protocols must be accurate, complete, and compliant | Human review remains mandatory for all generated content |
| **AI-Related Risks** — Incorrect or fabricated content | Validation guardrails, SPIRIT checklist, human oversight |
| **Data Security** — Sensitive study information | Secure storage, role-based access control, encryption |
| **Adoption Challenges** — Resistance from experienced writers | Intuitive design, training programs, gradual rollout |

---

## Success Metrics

- Reduce protocol drafting time significantly (target: 50%+ reduction)
- Produce structurally complete and compliant drafts (SPIRIT checklist pass rate)
- Improve consistency across documents
- Achieve wide adoption by clinical writing teams
- Faster study startup timelines
- Improved audit readiness

---

## Stakeholders

| Role | Responsibility |
|---|---|
| Clinical Scientists | Design the study |
| Medical Writers | Develop protocol documents |
| Biostatisticians | Define statistical methods |
| Regulatory Affairs | Ensure compliance |
| Investigators | Execute the study |
| Ethics Committees | Approve study conduct |
| Data Managers | Handle data collection |
| Sponsors | Provide oversight and funding |

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

You are free to use, modify, and distribute this software, provided that proper attribution is given by including the original copyright notice.

---

## Contributing

Contributions are welcome! Here's how you can help:

### Getting Started

1. **Fork** the repository
2. **Clone** your fork:
   ```bash
   git clone https://github.com/YOUR_USERNAME/protocol-builder.git
   cd protocol-builder
   ```
3. **Create a branch** for your feature:
   ```bash
   git checkout -b feature/your-feature-name
   ```
4. **Install dependencies:**
   ```bash
   poetry install
   ```
5. **Make your changes** and run tests:
   ```bash
   poetry run pytest tests/ -v
   ```
6. **Commit** with a descriptive message:
   ```bash
   git commit -m "feat: add your feature description"
   ```
7. **Push** your branch:
   ```bash
   git push -u origin feature/your-feature-name
   ```
8. Open a **Pull Request** on GitHub

### Contribution Guidelines

- Follow existing code style and project structure
- Write tests for new features
- Keep commits focused and atomic — one feature/fix per commit
- Use descriptive commit messages (e.g., `feat:`, `fix:`, `docs:`, `refactor:`)
- Ensure Docker builds pass before submitting a PR
- Do not commit `.env` files, secrets, or credentials

### Areas for Contribution

| Area | Description |
|---|---|
| **AI Integration** | Connect real LLM providers for narrative generation |
| **Templates** | Add more protocol templates beyond ICH M11 |
| **Export Formats** | Add HTML, Markdown, or HL7 FHIR export |
| **Testing** | Improve test coverage, add integration tests |
| **Documentation** | Improve docs, add usage examples, tutorials |
| **UI/UX** | Enhance Streamlit frontend, improve form flows |
| **Integrations** | Connect to CTMS, EDC, or other clinical systems |
| **Bug Fixes** | Check issues tab for known bugs |

### Reporting Issues

- Use the [GitHub Issues](https://github.com/saney-9/protocol-builder/issues) tab
- Include steps to reproduce, expected vs actual behavior, and screenshots if applicable

### Code of Conduct

Be respectful, constructive, and collaborative. All contributors are expected to maintain a professional and inclusive environment.
