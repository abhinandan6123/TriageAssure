<div align="center">

<img src="docs/assets/hero.svg" alt="TriageAssure: counting is not corroboration" width="100%">

[![CI](https://github.com/abhinandan6123/TriageAssure/actions/workflows/ci.yml/badge.svg)](https://github.com/abhinandan6123/TriageAssure/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![API](https://img.shields.io/badge/API-FastAPI-009688)](https://fastapi.tiangolo.com/)
[![Deployment](https://img.shields.io/badge/Deployment-Render-46E3B7)](https://render.com/)

**[🚀 Live app](https://triageassure.onrender.com/) · [🛡️ Workspace](https://triageassure.onrender.com/workspace) · [📘 API](https://triageassure.onrender.com/docs) · [🧪 Status](#-experiment-status) · [⚡ Quick start](#-quick-start)**

</div>

TriageAssure is a research and software prototype for investigating a central security-operations problem: **multiple alerts or observations do not necessarily constitute independent corroboration**. The research code studies alert closure under redundant evidence and uncertain provenance using Robust Component Closure (RCC) and the AP-RDC research framework.

The repository combines (1) a reproducible research codebase and experiment evidence, (2) a read-only research observability console, and (3) an interactive AI-assisted SOC analyst workspace prototype. These are related but distinct parts of the project; the product workspace must not be mistaken for a production SOC or a validated deployment of every research result.

---

## 🌐 Live project links

| Resource | Link | Purpose |
|---|---|---|
| GitHub repository | [abhinandan6123/TriageAssure](https://github.com/abhinandan6123/TriageAssure) | Source code, research evidence, issues and releases |
| Render application | [triageassure.onrender.com](https://triageassure.onrender.com/) | Deployed application entry point |
| Research console | [Open research console](https://triageassure.onrender.com/) | Read-only research/evidence dashboard |
| SOC analyst workspace | [Open SOC workspace](https://triageassure.onrender.com/workspace) | Interactive incident workflow prototype |
| API documentation | [FastAPI Swagger UI](https://triageassure.onrender.com/docs) | Interactive API schema |
| Health endpoint | [API health](https://triageassure.onrender.com/api/health) | Service health response |
| Research overview API | [Overview JSON](https://triageassure.onrender.com/api/overview) | Research artifact counts and scope |
| Workspace status API | [Workspace status JSON](https://triageassure.onrender.com/api/workspace/status) | Workspace and research-engine status |
| Render dashboard | [Render](https://dashboard.render.com/) | Deployment logs, environment and service settings |
| CI workflow | [GitHub Actions](https://github.com/abhinandan6123/TriageAssure/actions) | Automated checks |

**Availability note:** These are the project’s configured URLs. Hosting availability, latest deployment commit and live service health can change; check the endpoints and Render deployment log before a presentation or release.

---

## 🔍 At a glance

| Component | What it does | What it does not claim |
|---|---|---|
| RCC/AP-RDC research library | Implements research methods for robust alert closure, evidence dependence and provenance-aware reasoning | A universally validated SOC decision engine |
| Experiment suite | Runs configured simulation, investigator, calibration and evidence-transfer studies | That every experiment's hypothesis or decision criterion passed |
| Research console (`/`) | Displays indexed metrics, experiment groups, figures, submitted outputs and archives | Live SIEM ingestion or hosted model inference |
| SOC workspace (`/workspace`) | Supports incident intake, demo triage, specialist analysis, optional Groq LLM assistance, analyst decisions and audit history | Production SOC operations, calibrated risk probabilities or automatic containment |
| Research certificate route | Attempts RCC/AP-RDC certification only when a compatible validated model bundle and required inputs are available | A certificate when the fitted model/calibration artifact is absent |


## 💡 The idea

<img src="docs/assets/idea.svg" alt="Repeated alerts grouped into evidence components" width="100%">

## 🔄 Live workflow

<img src="docs/assets/workflow.svg" alt="Intake, analysis, specialists, human decision, audit" width="100%">

## 🏗️ Architecture

```mermaid
flowchart TB
    U[Analyst / Researcher] --> UI[Web UI]
    UI --> API[FastAPI application]
    API --> RC[Research Console APIs]
    API --> WS[Workspace APIs]
    RC --> EV[Metrics / Figures / Submitted Evidence]
    WS --> DB[(SQLite by default)]
    WS --> PG[(PostgreSQL when DATABASE_URL is configured)]
    WS --> AG[Deterministic specialist workflow]
    AG --> LLM[Optional Groq chat completion]
    WS --> RCC[RCC / AP-RDC runtime bridge]
    RCC --> ART[Validated model + calibration artifact]
    SRC[Research source + experiments] --> RC
    SRC --> RCC
    classDef ui fill:#0e7490,stroke:#22d3ee,color:#fff
    classDef core fill:#6d28d9,stroke:#c4b5fd,color:#fff
    classDef data fill:#047857,stroke:#6ee7b7,color:#fff
    classDef guard fill:#b45309,stroke:#fcd34d,color:#fff
    class U,UI ui
    class API,RC,WS,AG,LLM core
    class EV,DB,PG,SRC data
    class RCC,ART guard
```

### Request lifecycle

```mermaid
sequenceDiagram
    autonumber
    actor A as Analyst
    participant W as Workspace API
    participant S as Specialists
    participant R as RCC bridge
    A->>W: Create incident
    A->>W: Run analysis
    W->>S: Deterministic workflow
    S-->>A: Advisory recommendation
    A->>W: Request certificate
    W->>R: Check model artifact
    R-->>A: Certificate, or unavailable (fail closed)
    A->>W: Record human decision
```

The runtime is intentionally guarded. Without a compatible fitted RCC/AP-RDC model and calibration artifact, the research-engine status reports the engine as unavailable and certification requests fail closed. The included synthetic fixtures are for tests and must not be represented as trained production models.

## ✨ Key capabilities

### Research and evidence
- RCC/AP-RDC research implementation in `src/triage_assure/`.
- Experiment definitions and execution scripts in `configs/` and `experiments/`.
- Unit, equation, investigator, audit and workspace tests in `tests/`.
- Curated outputs, original submitted archives, extracted copies and figures in `results/`.
- Mathematical specification, audit/proof material, reproducibility report, deviations, novelty discussion and submission dossier in `documentation/`.

### Research observability console
The root page (`/`) is a read-only view over repository evidence. Its API includes:
- `GET /api/health`
- `GET /api/overview`
- `GET /api/experiments`
- `GET /api/metrics`
- `GET /api/evidence/{category}/{file_path}`
- `GET /api/archive/{filename}`

### SOC analyst workspace
The workspace is served at `/workspace`. Workspace routes are under `/api/workspace`:
- `GET /status`
- `GET /incidents`
- `POST /incidents`
- `GET /incidents/{incident_id}`
- `POST /incidents/{incident_id}/analyze`
- `POST /incidents/{incident_id}/agents/run`
- `POST /incidents/{incident_id}/decision`
- `GET /incidents/{incident_id}/audit`
- `GET /audit`
- `GET /research-engine`
- `POST /incidents/{incident_id}/research-certificate`

The specialist workflow contains deterministic analyst functions (Alert Analyst, Evidence Investigator, RCC/AP-RDC Specialist, Challenger and Response Planner) and an optional LLM assistant. It is a coordinated workflow, not six autonomous agents. Recommendations are advisory; human review is required and live response execution is disabled.

## 🧰 Technology stack

| Layer | Technologies |
|---|---|
| Language | Python 3.11+ |
| Research/scientific computing | NumPy, SciPy, pandas, scikit-learn, NetworkX |
| API | FastAPI, Pydantic, Uvicorn |
| Persistence | SQLite default; PostgreSQL connection path when `DATABASE_URL` is set |
| LLM integration | OpenAI-compatible Python client targeting Groq; optional |
| Frontend | HTML, CSS, vanilla JavaScript |
| Testing | pytest |
| Deployment | Render Blueprint; Docker Compose files are included for local container use |
| Documentation/evidence | Markdown, DOCX reports, CSV/JSON, PNG/PDF figures |

---

## ⚡ Quick start

### 1. Clone and create an environment

```bash
git clone https://github.com/abhinandan6123/TriageAssure.git
cd TriageAssure
python -m venv .venv
```

Activate it:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

### 2. Install dependencies

For research and experiment work:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

For the web application:

```bash
python -m pip install -r product/requirements.txt
```

For optional GPU/model experiment paths only, review `requirements-llm.txt` and the relevant experiment guide before installing heavyweight dependencies.

### 3. Run the application

From the repository root:

```bash
python -m uvicorn product.api.main:app --host 127.0.0.1 --port 8000
```

Open:
- Research console: `http://127.0.0.1:8000/`
- SOC workspace: `http://127.0.0.1:8000/workspace`
- Swagger API docs: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/api/health`

### 4. Run tests

```bash
# Core research checks
python -m pytest -q tests/test_all.py
python -m pytest -q tests/test_investigators.py
python -m pytest -q tests/test_equations.py

# Workspace API checks
python -m pytest -q tests/test_workspace_api.py

# Full suite (may take longer)
python -m pytest -q
```

The CI workflow currently runs the three core research test groups. Do not infer that the full test suite passes merely because CI passes those selected groups.

---

## ⚙️ Configuration

### Workspace persistence

- Without `DATABASE_URL`, the workspace uses SQLite at `/tmp/triageassure_workspace.db` by default (overridable using `TRIAGEASSURE_DB_PATH`).
- When `DATABASE_URL` is present, the code selects its PostgreSQL connection path using `psycopg`.
- The included schema initialization is lightweight; it is not a full migration framework. Verify the deployed database schema, persistence, backups and restore procedures before relying on it.
- A Render free instance's local filesystem should be treated as ephemeral. Use a managed database for records that must survive restarts/redeploys.

### Optional Groq LLM

The current implementation reads:
- `GROQ_API_KEY` — secret API key (server-side only)
- `GROQ_MODEL` — optional model identifier; default is `openai/gpt-oss-20b`

The API client targets `https://api.groq.com/openai/v1`. Configure the key in Render Environment or another secret manager. **Never put the key in frontend JavaScript, commit it to Git, or paste it into an issue.** A configured key only indicates configuration presence; it is not proof that the provider is reachable or that a particular request succeeds. Test with synthetic, non-sensitive data and review provider data-handling terms first.

### RCC/AP-RDC model artifact

The research runtime expects a compatible model artifact selected through `TRIAGEASSURE_RCC_MODEL_PATH`. The artifact must meet the schema and validation requirements in [`MODEL_DEPLOYMENT.md`](MODEL_DEPLOYMENT.md) and [`PRODUCTION_READINESS_AND_DEPLOYMENT.md`](PRODUCTION_READINESS_AND_DEPLOYMENT.md). The repository does not include a validated production model bundle. Do not substitute the synthetic test fixture.

---

## 🚢 Deployment

The repository includes `render.yaml`. It defines a Python web service on the `main` branch, installs `product/requirements.txt`, and starts:

```bash
python -m uvicorn product.api.main:app --host 0.0.0.0 --port $PORT
```

Deployment steps:
1. Connect the GitHub repository to Render or use the existing Render service.
2. Confirm the service is deploying the intended `main` branch/commit.
3. Review build and runtime logs.
4. Configure secrets and `DATABASE_URL` in the Render dashboard as required.
5. Confirm `/api/health`, `/`, `/workspace`, `/docs`, `/api/overview` and `/api/workspace/status`.
6. Create a synthetic test incident and verify the workflow; do not use confidential production alerts.
7. Verify database persistence across a restart if persistence is required.

See [`DEPLOYMENT.md`](DEPLOYMENT.md) and [`documentation/OPERATIONS_RUNBOOK.md`](documentation/OPERATIONS_RUNBOOK.md).

## 🗺️ Repository map

```text
.
├── .github/workflows/ci.yml
├── configs/                    # Frozen experiment configurations
├── documentation/              # Research, audit, deployment and operations docs
├── experiments/                # Experiment runners and analysis utilities
├── manuscript/                 # Manuscript-related README / submission notes
├── product/
│   ├── api/main.py              # FastAPI app + research console endpoints
│   ├── web/                     # Research console and SOC workspace frontend
│   └── workspace/               # Workspace API and RCC runtime bridge
├── results/
│   ├── metrics/                 # Curated result/decision artifacts
│   ├── submitted_archives/      # Original submitted experiment archives
│   ├── submitted_outputs/       # Extracted archive contents
│   └── figures/                 # Research diagrams and figures
├── src/triage_assure/            # Research implementation
├── tests/                       # Research and product tests
├── DEPLOYMENT.md
├── MODEL_DEPLOYMENT.md
├── PRODUCTION_READINESS_AND_DEPLOYMENT.md
├── PRODUCTION_RELEASE_STATUS.md
├── PRODUCT_RELEASE_NOTES.md
├── render.yaml
└── run_all.py
```

## 📊 Research evidence and interpretation

The evidence index is [`results/EVIDENCE_INDEX.md`](results/EVIDENCE_INDEX.md). The experiment decision outcomes and project-level completion status are not interchangeable:
- “Completed” records that project work was closed out; it does not mean every hypothesis or decision criterion was supported.
- Owner-submitted archives and extracted outputs are retained as evidence inputs.
- Packaging and documentation work must not be described as a fresh rerun of every model experiment.
- Exp8 and Exp17llm have not been run with the real models. Do not cite any Exp8 or Exp17llm file or figure as a result.
- Use `documentation/REPRODUCIBILITY_REPORT.md`, `documentation/DECISION_REPORT.md`, `documentation/DEVIATIONS.md` and `FINAL_VALIDATION_REPORT.md` for the detailed record.

## 🔐 Security, safety and deployment boundary

**This repository is not approved for live SOC alert ingestion or automated incident response.**
- No live SIEM/EDR ingestion connector is included.
- No live threat-intelligence verification is claimed.
- The demo risk score is a transparent text/severity heuristic, not a calibrated probability.
- No fitted deployable RCC/AP-RDC model/calibration bundle is included in this snapshot.
- The application does not provide complete production authentication, RBAC or tenant isolation.
- Response actions are not executed. Analyst recommendations remain proposals requiring human approval.
- Do not submit confidential, regulated or customer security data to a publicly accessible demo.
- Review CORS, access control, secrets, database durability, retention, logging and provider data handling before any broader deployment.

See [`SECURITY_AND_LIMITATIONS.md`](SECURITY_AND_LIMITATIONS.md).

## 📚 Documentation index

| Document | Description |
|---|---|
| [`DEPLOYMENT.md`](DEPLOYMENT.md) | Render and local deployment instructions |
| [`MODEL_DEPLOYMENT.md`](MODEL_DEPLOYMENT.md) | RCC/AP-RDC model bundle requirements |
| [`PRODUCTION_READINESS_AND_DEPLOYMENT.md`](PRODUCTION_READINESS_AND_DEPLOYMENT.md) | Production gates and hardening plan |
| [`PRODUCTION_RELEASE_STATUS.md`](PRODUCTION_RELEASE_STATUS.md) | Implemented vs. not implemented release status |
| [`PRODUCT_RELEASE_NOTES.md`](PRODUCT_RELEASE_NOTES.md) | Product workspace release notes |
| [`documentation/ARCHITECTURE.md`](documentation/ARCHITECTURE.md) | System components and data flow |
| [`documentation/API_REFERENCE.md`](documentation/API_REFERENCE.md) | API route reference |
| [`documentation/RESEARCH_AND_EVIDENCE_GUIDE.md`](documentation/RESEARCH_AND_EVIDENCE_GUIDE.md) | Research workflow and evidence map |
| [`documentation/OPERATIONS_RUNBOOK.md`](documentation/OPERATIONS_RUNBOOK.md) | Deployment verification and routine operations |
| [`documentation/SECURITY_AND_LIMITATIONS.md`](documentation/SECURITY_AND_LIMITATIONS.md) | Security boundaries and risk controls |
| [`documentation/RELEASE_CHECKLIST.md`](documentation/RELEASE_CHECKLIST.md) | Release and handover checklist |
| [`documentation/CONTRIBUTING.md`](documentation/CONTRIBUTING.md) | Contribution and reproducibility expectations |
