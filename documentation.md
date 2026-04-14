# Clinical Protocol Generation Tool — Documentation

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Technology Stack](#technology-stack)
3. [USDM Compliance](#usdm-compliance)
4. [Authentication & Roles](#authentication--roles)
5. [Features](#features)
6. [API Reference](#api-reference)
7. [Database Schema](#database-schema)
8. [Deployment](#deployment)
9. [Getting Started — Step by Step](#getting-started--step-by-step)
10. [Upload & Parse](#upload--parse)
11. [Debugging & Useful Commands](#debugging--useful-commands)
12. [Roadmap](#roadmap)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     Docker Compose Network                      │
│                                                                 │
│  ┌─────────────┐   ┌──────────────┐   ┌─────────────────────┐  │
│  │  Streamlit   │──▶│  FastAPI      │──▶│  Neo4j 5 Community  │  │
│  │  Frontend    │   │  Backend      │   │  Graph Database     │  │
│  │  :8501       │   │  :8000        │   │  :7474 / :7687      │  │
│  └─────────────┘   └──────────────┘   └─────────────────────┘  │
│                           │                                     │
│                    ┌──────┴──────┐                               │
│                    │  AI Service │                               │
│                    │  (Pluggable)│                               │
│                    └─────────────┘                               │
└─────────────────────────────────────────────────────────────────┘
```

### Services

| Service       | Container             | Port  | Purpose                              |
|---------------|-----------------------|-------|--------------------------------------|
| **Frontend**  | `protocol-frontend`   | 8501  | Streamlit multi-step UI              |
| **Backend**   | `protocol-backend`    | 8000  | FastAPI REST API                     |
| **Database**  | `protocol-neo4j`      | 7474  | Neo4j graph database (USDM model)   |

---

## Technology Stack

| Layer          | Technology                          | Version  |
|----------------|-------------------------------------|----------|
| Frontend       | Streamlit                           | 1.56+    |
| Backend        | FastAPI + Uvicorn                   | 0.115+   |
| Database       | Neo4j Community                     | 5.x      |
| Language       | Python                              | 3.12     |
| Data Models    | Pydantic v2                         | 2.12+    |
| PDF Export     | fpdf2 (DejaVu Sans Unicode font)    | 2.8+     |
| Word Export    | python-docx                         | 1.2+     |
| Auth           | JWT (python-jose) + bcrypt (passlib)| -        |
| Packaging      | Poetry                              | -        |
| Deployment     | Docker Compose                      | -        |

---

## USDM Compliance

The tool implements the CDISC Unified Study Definitions Model (USDM) as a graph database in Neo4j.

### USDM Entity Graph

```
Study (root)
├── HAS_VERSION → StudyProtocolVersion
│     (version_number, version_date, status, change_summary)
│
├── HAS_DESIGN → StudyDesign
│   ├── HAS_ARM → StudyArm
│   │     (name, type, description, size)
│   ├── HAS_EPOCH → StudyEpoch
│   │   └── HAS_ENCOUNTER → Encounter
│   │       └── HAS_ACTIVITY → Activity
│   │             (name, type, description, is_conditional)
│   └── HAS_CELL → StudyCell
│       ├── BELONGS_TO_ARM → StudyArm
│       └── BELONGS_TO_EPOCH → StudyEpoch
│
├── HAS_OBJECTIVE → StudyObjective
│     (type: Primary|Secondary|Exploratory, description)
│
├── HAS_ENDPOINT → StudyEndpoint
│     (type, description, measurement, timepoint)
│
├── HAS_POPULATION → StudyPopulation
│   └── HAS_CRITERION → EligibilityCriterion
│         (type: Inclusion|Exclusion, description, category)
│
├── HAS_INTERVENTION → StudyIntervention
│     (name, type, dose, route, frequency, duration)
│
├── HAS_RATIONALE → Rationale
├── HAS_STATISTICAL_PLAN → StatisticalPlan
└── HAS_SAFETY_PLAN → SafetyPlan
```

### USDM Entities Implemented

| USDM Entity              | Neo4j Label           | Status |
|---------------------------|-----------------------|--------|
| Study                     | `Study`               | ✅     |
| StudyProtocolVersion      | `StudyProtocolVersion`| ✅     |
| StudyDesign               | `StudyDesign`         | ✅     |
| StudyArm                  | `StudyArm`            | ✅     |
| StudyEpoch                | `StudyEpoch`          | ✅     |
| Encounter                 | `Encounter`           | ✅     |
| Activity                  | `Activity`            | ✅     |
| StudyCell (Arm × Epoch)   | `StudyCell`           | ✅     |
| StudyObjective            | `StudyObjective`      | ✅     |
| StudyEndpoint             | `StudyEndpoint`       | ✅     |
| StudyPopulation           | `StudyPopulation`     | ✅     |
| EligibilityCriterion      | `EligibilityCriterion`| ✅     |
| StudyIntervention         | `StudyIntervention`   | ✅     |

---

## Authentication & Roles

### Role-Based Access Control (RBAC)

| Role             | Permissions                                              |
|------------------|----------------------------------------------------------|
| **Admin**        | Full access: manage users, all CRUD, system settings     |
| **Medical Writer** | Create & edit protocols, generate documents, export    |
| **Reviewer**     | View protocols, add comments, validate, approve          |
| **Viewer**       | Read-only access to protocols and documents              |

### Auth Flow

```
1. User logs in via /api/v1/auth/login → receives JWT token
2. Frontend stores token in session state
3. All API requests include Authorization: Bearer <token>
4. Backend validates token + role on every request
5. UI shows/hides features based on user role
```

### Endpoints

| Method | Endpoint                | Description                    | Access       |
|--------|-------------------------|--------------------------------|--------------|
| POST   | `/api/v1/auth/register` | Register new user              | Admin only   |
| POST   | `/api/v1/auth/login`    | Login, get JWT token           | Public       |
| GET    | `/api/v1/auth/me`       | Get current user profile       | Authenticated|
| GET    | `/api/v1/auth/users`    | List all users                 | Admin only   |

---

## Features

### 1. Multi-Step Protocol Builder (10 Steps)

| Step | Section                  | Description                                |
|------|--------------------------|--------------------------------------------|
| 1    | Study Identification     | Title, sponsor, phase, indication          |
| 2    | Scientific Rationale     | Disease background, mechanism, prior data  |
| 3    | Objectives & Endpoints   | Primary/secondary/exploratory objectives   |
| 4    | Study Design             | Randomization, blinding, arms, durations   |
| 5    | Study Schedule (USDM)    | Epochs, encounters, activities, SOA grid   |
| 6    | Study Population         | Eligibility criteria, sample size          |
| 7    | Interventions            | Drug details, dosing, route                |
| 8    | Statistical Considerations| Sample size justification, analysis plans |
| 9    | Safety Monitoring        | AE reporting, DSMB, stopping rules        |
| 10   | Review & Generate        | Validate, generate, export, preview        |

### 2. Protocol Generation

- Generates 19-section ICH M11-compliant protocol document
- Sections: Title Page, Synopsis, TOC, Abbreviations, Introduction, Rationale, Objectives, Design, Population, Intervention, Concomitant Therapy, Discontinuation, Assessments (with SOA), Statistics, Safety, Quality, Regulatory, References, Appendices

### 3. Export Formats

| Format         | Description                                        |
|----------------|----------------------------------------------------|
| **Word (.docx)** | Formatted document with styles, headers, sections |
| **PDF**          | Professional PDF with DejaVu Sans Unicode font    |
| **USDM JSON**   | CDISC USDM-compliant JSON export                  |

### 4. SPIRIT Validation

- Validates protocol against SPIRIT 2013 checklist (33 items)
- Returns score, pass/fail/warning counts, item-level details
- Categories: Administrative, Introduction, Methods, Ethics

### 5. Visual Schedule of Activities (SOA)

- Interactive grid: Encounters (columns) × Activities (rows)
- Auto-generated from USDM epoch/encounter/activity data
- Checkmarks show which activities occur at each visit
- Grouped by epoch (Screening, Treatment, Follow-up)

### 6. AI-Powered Protocol Content (Pluggable)

- Service interface for LLM integration
- Placeholder implementation returns template-based content
- Ready for OpenAI GPT-4, Claude, or local LLM integration
- Generates: section narratives, eligibility criteria suggestions, synopsis

### 7. Saved Studies Dashboard

- List all saved studies from Neo4j
- Load, view, duplicate, or delete existing protocols
- Filter by phase, sponsor, therapeutic area, status
- Quick summary cards with key metadata

### 8. Protocol Amendment Tracking

- Automatic version history tracking in Neo4j
- Version comparison (diff view)
- Change summaries associated with each version
- Amendment audit trail with timestamps and user attribution

### 9. Role-Based Parallel Editing

- Section-level locking: only one editor per section at a time
- Medical Writers can edit; Reviewers can comment
- Admin can override locks and manage access
- Real-time status indicators per section

### 10. Upload & Parse Protocol Documents

- **Supported inputs:** PDF, DOCX files, or public URLs
- **Regex extraction (default):** Pattern-based extraction for all protocol fields — title, sponsor, phase, indication, design, population, objectives, endpoints, interventions, statistics, safety
- **AI extraction (toggle):** Enable the AI toggle, provide an OpenAI API key, and the LLM (GPT-4o-mini by default) extracts and structures all fields from the document text
- **Preview panel:** Expandable sections show each extracted field group before loading
- **One-click load:** Extracted fields populate the 10-step Protocol Builder, including list-based fields (criteria, objectives, endpoints, interventions, arms, epochs)
- **URL support:** Fetches HTML or PDF content from a URL and parses it the same way

---

## API Reference

### Studies

| Method | Endpoint                              | Description               |
|--------|---------------------------------------|---------------------------|
| POST   | `/api/v1/studies/`                    | Create study in Neo4j     |
| GET    | `/api/v1/studies/`                    | List all studies          |
| GET    | `/api/v1/studies/{study_id}`          | Get study by ID           |
| DELETE | `/api/v1/studies/{study_id}`          | Delete study              |
| POST   | `/api/v1/studies/validate`            | SPIRIT validation         |

### Protocol

| Method | Endpoint                                  | Description                  |
|--------|-------------------------------------------|------------------------------|
| POST   | `/api/v1/protocol/generate/{study_id}`    | Generate from saved study    |
| POST   | `/api/v1/protocol/generate-from-input`    | Generate from input + save   |
| POST   | `/api/v1/protocol/export/{study_id}`      | Export Word from saved study |
| POST   | `/api/v1/protocol/export-from-input`      | Export Word from input       |
| POST   | `/api/v1/protocol/pdf-from-input`         | Export PDF from input        |
| GET    | `/api/v1/protocol/usdm-export/{study_id}` | USDM JSON export            |

### Auth

| Method | Endpoint                  | Description          |
|--------|---------------------------|----------------------|
| POST   | `/api/v1/auth/register`   | Register user        |
| POST   | `/api/v1/auth/login`      | Login, get JWT       |
| GET    | `/api/v1/auth/me`         | Current user profile |
| GET    | `/api/v1/auth/users`      | List users (admin)   |

### AI

| Method | Endpoint                      | Description                    |
|--------|-------------------------------|--------------------------------|
| POST   | `/api/v1/ai/generate-section` | AI-generate a protocol section |
| POST   | `/api/v1/ai/suggest-criteria` | AI-suggest eligibility criteria|

### Upload & Parse

| Method | Endpoint                  | Description                              |
|--------|---------------------------|------------------------------------------|
| POST   | `/api/v1/upload/file`     | Upload PDF/DOCX, extract protocol fields |
| POST   | `/api/v1/upload/url`      | Fetch URL content, extract fields        |

---

## Database Schema

### Neo4j Constraints

```cypher
CREATE CONSTRAINT study_id FOR (s:Study) REQUIRE s.id IS UNIQUE
CREATE CONSTRAINT study_protocol_id FOR (s:Study) REQUIRE s.protocol_id IS UNIQUE
CREATE CONSTRAINT objective_id FOR (o:StudyObjective) REQUIRE o.id IS UNIQUE
CREATE CONSTRAINT endpoint_id FOR (e:StudyEndpoint) REQUIRE e.id IS UNIQUE
CREATE CONSTRAINT population_id FOR (p:StudyPopulation) REQUIRE p.id IS UNIQUE
CREATE CONSTRAINT criterion_id FOR (c:EligibilityCriterion) REQUIRE c.id IS UNIQUE
CREATE CONSTRAINT intervention_id FOR (i:StudyIntervention) REQUIRE i.id IS UNIQUE
CREATE CONSTRAINT arm_id FOR (a:StudyArm) REQUIRE a.id IS UNIQUE
CREATE CONSTRAINT design_id FOR (d:StudyDesign) REQUIRE d.id IS UNIQUE
CREATE CONSTRAINT epoch_id FOR (e:StudyEpoch) REQUIRE e.id IS UNIQUE
CREATE CONSTRAINT encounter_id FOR (e:Encounter) REQUIRE e.id IS UNIQUE
CREATE CONSTRAINT activity_id FOR (a:Activity) REQUIRE a.id IS UNIQUE
CREATE CONSTRAINT cell_id FOR (c:StudyCell) REQUIRE c.id IS UNIQUE
CREATE CONSTRAINT version_id FOR (v:StudyProtocolVersion) REQUIRE v.id IS UNIQUE
CREATE CONSTRAINT user_id FOR (u:User) REQUIRE u.id IS UNIQUE
CREATE CONSTRAINT user_email FOR (u:User) REQUIRE u.email IS UNIQUE
```

---

## Deployment

### Prerequisites
- Docker & Docker Compose
- Ports 7474, 7687, 8000, 8501 available

### Quick Start

```bash
docker compose up -d --build
```

### Access Points

| Service         | URL                         |
|-----------------|-----------------------------|
| Frontend        | http://localhost:8501        |
| Backend API     | http://localhost:8000        |
| API Docs        | http://localhost:8000/docs   |
| Neo4j Browser   | http://localhost:7474        |

### Default Credentials

| Service    | Email / Username          | Password                                          |
|------------|---------------------------|---------------------------------------------------|
| Neo4j      | neo4j                     | protocol_writer_2024                              |
| Backend    | admin@protocol.local      | admin123                                          |
| Frontend   | admin@protocol.local      | admin123                                          |
| JWT Secret | —                         | protocol-writer-secret-key-change-in-production   |

> **Note:** Frontend and Backend share the same application credentials. Change all default passwords before deploying to production.

---

## Getting Started — Step by Step

### 1. Prerequisites

- **Docker Desktop** installed and running ([download](https://www.docker.com/products/docker-desktop/))
- **Docker Compose** v2+ (bundled with Docker Desktop)
- Ports **7474**, **7687**, **8000**, **8501** must be free

Verify installation:

```bash
docker --version
docker compose version
```

### 2. Clone & Navigate

```bash
cd path/to/protocol-writer/project
```

### 3. Start the Application

```bash
# Build images and start all services in detached mode
docker compose up -d --build
```

This starts three containers:
1. **protocol-neo4j** — Neo4j graph database
2. **protocol-backend** — FastAPI backend (waits for Neo4j to be healthy)
3. **protocol-frontend** — Streamlit UI (waits for backend)

### 4. Verify All Services Are Running

```bash
docker compose ps
```

Expected output: all three containers should show `running` (or `Up`).

### 5. Access the Application

| Service         | URL                         |
|-----------------|-----------------------------|
| Frontend        | http://localhost:8501        |
| Backend API     | http://localhost:8000        |
| API Docs (Swagger) | http://localhost:8000/docs |
| API Docs (ReDoc)   | http://localhost:8000/redoc |
| Neo4j Browser   | http://localhost:7474        |

### 6. Stop the Application

```bash
# Stop all services
docker compose down

# Stop and remove volumes (wipes database data)
docker compose down -v
```

---

## Debugging & Useful Commands

### Container Logs

```bash
# View logs for all services (follow mode)
docker compose logs -f

# View logs for a specific service
docker compose logs -f backend
docker compose logs -f frontend
docker compose logs -f neo4j

# View last 100 lines of backend logs
docker compose logs --tail=100 backend
```

### Container Shell Access

```bash
# Open a shell inside the backend container
docker compose exec backend bash

# Open a shell inside the frontend container
docker compose exec frontend bash

# Open a shell inside the Neo4j container
docker compose exec neo4j bash
```

### Restart Individual Services

```bash
# Restart only the backend (useful after code changes)
docker compose restart backend

# Rebuild and restart a single service
docker compose up -d --build backend
```

### Neo4j — Cypher Queries via CLI

```bash
# Open the Neo4j cypher-shell inside the container
docker compose exec neo4j cypher-shell -u neo4j -p protocol_writer_2024

# Example queries once inside cypher-shell:
# MATCH (n) RETURN labels(n), count(n);          -- Count nodes by label
# MATCH (s:Study) RETURN s.title, s.protocol_id; -- List all studies
# MATCH (n) DETACH DELETE n;                      -- ⚠️ Delete all data
```

### Health Checks

```bash
# Check if Backend API is reachable
curl http://localhost:8000/docs

# Check Neo4j status
curl http://localhost:7474

# Check backend health from inside docker network
docker compose exec frontend curl http://backend:8000/docs
```

### Running Tests

```bash
# Run tests inside the backend container
docker compose exec backend pytest -v

# Run a specific test file
docker compose exec backend pytest tests/test_models.py -v

# Run tests with print output visible
docker compose exec backend pytest -v -s
```

### Running Locally (Without Docker)

```bash
# Install dependencies
pip install poetry
poetry install

# Start Neo4j separately (or use a local install on port 7687)

# Start the backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Start the frontend (in a second terminal)
streamlit run frontend/app.py --server.port=8501 --server.address=0.0.0.0
```

### Docker Cleanup Commands

```bash
# Remove all stopped project containers
docker compose down

# Remove containers + volumes (fresh start, wipes DB)
docker compose down -v

# Remove dangling/unused Docker images
docker image prune -f

# Full cleanup — containers, networks, volumes, images
docker system prune -af --volumes
```

### Environment Variable Overrides

Create a `.env` file in the project root to override defaults:

```env
NEO4J_URI=bolt://neo4j:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=protocol_writer_2024
APP_HOST=0.0.0.0
APP_PORT=8000
API_BASE=http://backend:8000/api/v1
```

### Common Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| Backend exits immediately | Neo4j not ready yet | Check `docker compose logs neo4j`; it health-checks automatically, just wait ~30s |
| `Connection refused` on :8000 | Backend container not running | `docker compose ps` then `docker compose up -d backend` |
| `Connection refused` on :8501 | Frontend container not running | `docker compose up -d frontend` |
| Neo4j Browser shows auth error | Wrong password | Use `neo4j` / `protocol_writer_2024` |
| Port already in use | Another service on that port | Stop conflicting service or change port in `docker-compose.yml` |
| Stale code after changes | Docker cache | Rebuild with `docker compose up -d --build` |
| Database needs reset | Corrupt or test data | `docker compose down -v` then `docker compose up -d --build` |

---

## Roadmap

### Phase 1 — Core Platform ✅
- [x] Multi-step protocol builder (10 steps)
- [x] ICH M11 protocol generation (19 sections)
- [x] SPIRIT 2013 validation
- [x] Word (.docx) export
- [x] PDF export with Unicode support
- [x] Neo4j graph database persistence
- [x] Docker Compose deployment

### Phase 2 — USDM Compliance ✅
- [x] StudyEpoch, Encounter, Activity entities
- [x] StudyCell (Arm × Epoch) design matrix
- [x] StudyProtocolVersion tracking
- [x] USDM-aligned node labels & relationships
- [x] Schedule of Activities from graph data

### Phase 3 — Enterprise Features 🚧
- [x] Authentication with JWT + role-based access (Admin, Medical Writer, Reviewer, Viewer)
- [x] Saved Studies Dashboard (browse, load, delete)
- [x] Visual SOA grid (Encounters × Activities matrix)
- [x] AI protocol content service (pluggable, placeholder)
- [x] USDM JSON export
- [x] Protocol amendment tracking & version history

### Phase 4 — Upload & Parse ✅
- [x] Document upload (PDF / DOCX) with field extraction
- [x] URL-based protocol parsing
- [x] Regex-based field extraction (all builder fields)
- [x] AI/LLM extraction toggle (OpenAI GPT-4o-mini / GPT-4o)
- [x] One-click load into Protocol Builder

### Phase 5 — Future
- [ ] Real-time collaborative editing with WebSockets
- [ ] Electronic signature for protocol approval
- [ ] Regulatory submission package builder (eCTD)
- [ ] Multi-language protocol support
- [ ] Audit trail with 21 CFR Part 11 compliance
- [ ] Integration with CTMS, EDC, and CDISC ODM
