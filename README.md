<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=220&section=header&text=TriageAssure&fontSize=64&fontColor=ffffff&animation=fadeIn" width="100%" alt="TriageAssure"/>

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&size=22&duration=3000&pause=800&color=A855F7&center=true&vCenter=true&width=760&lines=Counting+Is+Not+Corroboration;Alert+closure+under+redundant+evidence;Fail-closed+certification.+Human+decisions." alt="Counting is not corroboration"/>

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

## 🧪 Experiment status

| Experiment | Status |
|---|---|
| Exp4 (real AIT-ADS alerts) | 🟡 **LIMITED**: linked evidence is correlated (0.60), but M4 is not significantly better than M0 (p = 0.91). Rerun used the official CSV export, not the raw Zenodo JSON |
| Exp17 rule-based (simulated) | 🔴 B1 **fail** (upper limit 4.7% vs 4%) · 🟢 B2 pass · rerun matches saved files |
| Exp11 (saved results, not rerun) | 🟢 A1, A3, A5 pass · 🔴 A2 fail · 🟡 A4: 2 pass, 6 not covered |
| Exp8, Exp17llm (language models) | ⚪ **Not run** with the real models. No results are claimed |

## 💡 The idea

```mermaid
flowchart LR
    A1[Alert 1] --> G
    A2[Alert 2] --> G
    A3[Alert 3] --> G
    A4[Alert 4] --> G[Group by shared record or origin]
    A5[Other source] --> H[Separate origin]
    G --> R([2 evidence components, not 5])
    H --> R
    classDef a fill:#0e7490,stroke:#22d3ee,color:#fff
    classDef b fill:#be185d,stroke:#f9a8d4,color:#fff
    classDef c fill:#047857,stroke:#6ee7b7,color:#fff
    class A1,A2,A3,A4,G a
    class A5,H b
    class R c
```

*Illustration only, not a result.*

## 🏗️ System design and architecture

```mermaid
flowchart TB
    subgraph CL[Clients - untrusted input]
        RUI[Research console /]
        WUI[SOC workspace /workspace]
    end
    subgraph APP[FastAPI application - one Render service]
        RR[Research routes - read only]
        WR[Workspace routes]
        SP[Five specialist functions]
        RB[RCC bridge - fail closed]
    end
    subgraph DATA[Data and evidence]
        RES[(results/)]
        DB[(PostgreSQL or SQLite)]
        ART[Model and calibration - not included]
    end
    GQ[Groq API - optional and external]
    RUI --> RR --> RES
    WUI --> WR
    WR --> SP
    WR --> DB
    WR --> RB -.-> ART
    WR -.-> GQ
    classDef ui fill:#0e7490,stroke:#22d3ee,color:#fff
    classDef core fill:#6d28d9,stroke:#c4b5fd,color:#fff
    classDef data fill:#047857,stroke:#6ee7b7,color:#fff
    classDef guard fill:#b45309,stroke:#fcd34d,color:#fff
    class RUI,WUI ui
    class RR,WR,SP core
    class RES,DB data
    class RB,ART,GQ guard
```

| Design choice | Why it matters |
|---|---|
| One FastAPI service serves `/` and `/workspace` | Simple deployment; both share one process |
| Research and product layers are separate | A research algorithm in the repo does not certify workspace alerts |
| RCC certification fails closed | No certificate without a compatible model, calibration and typed observations |
| Groq is optional and external | Alert text crosses a trust boundary; use synthetic data |

## 🤖 Agent workflow

```mermaid
flowchart LR
    IN([Incident + baseline]) --> A[1 Alert Analyst]
    A --> B[2 Evidence Investigator]
    B --> C[3 RCC Specialist]
    C --> D[4 Challenger]
    D --> E[5 Response Planner]
    E --> F([Advisory findings])
    L[Optional Groq assistant] -.-> F
    F --> H{{Human analyst decides}}
    classDef s fill:#6d28d9,stroke:#c4b5fd,color:#fff
    classDef h fill:#047857,stroke:#6ee7b7,color:#fff
    classDef o fill:#be185d,stroke:#f9a8d4,color:#fff
    class A,B,C,D,E s
    class IN,F,H h
    class L o
```

These are five deterministic functions run in a fixed order, not autonomous agents.

| Specialist | Does | Does not |
|---|---|---|
| Alert Analyst | Summarises metadata and baseline | Verify the alert origin |
| Evidence Investigator | Checks indicator format and duplicates | Query threat intelligence |
| RCC/AP-RDC Specialist | Reports engine and artifact status | Issue a certificate |
| Challenger | Flags missing evidence and assumptions | Decide the case |
| Response Planner | Suggests next steps | Execute anything |

## 🔁 End-to-end application

```mermaid
sequenceDiagram
    autonumber
    actor A as Analyst
    participant API as Workspace API
    participant DB as Database
    participant S as Specialists
    participant G as Groq (optional)
    A->>API: POST /incidents
    API->>DB: Save incident and audit event
    A->>API: POST /incidents/{id}/analyze
    API->>DB: Store baseline analysis
    A->>API: POST /incidents/{id}/agents/run
    API->>S: Run five functions
    opt use_llm = true
        API->>G: Chat completion
    end
    API->>DB: Store agent run
    API-->>A: Advisory findings
    A->>API: POST /incidents/{id}/decision
    API->>DB: Decision, rationale, audit
```

### Baseline score

`score = min(0.97, 0.28 + 0.13 × high-risk terms + 0.07 × medium terms)`, then adjusted by severity (critical floor 0.88, high floor 0.72, low cap 0.38). It is a transparent heuristic, **not a probability**.

## 🔬 RCC / AP-RDC research pipeline

```mermaid
flowchart LR
    O[Typed observations] --> P[Provenance links] --> B[Admissible blocks] --> M[Maximise over partitions] --> U[Upper bound on attack log-odds]
    U --> T{Below threshold and required observations present?}
    T -- yes --> L[Risk ledger] --> C[Close]
    T -- no --> E[Keep for review]
    classDef a fill:#6d28d9,stroke:#c4b5fd,color:#fff
    classDef g fill:#047857,stroke:#6ee7b7,color:#fff
    classDef y fill:#b45309,stroke:#fcd34d,color:#fff
    class O,P,B,M,U a
    class C g
    class T,L,E y
```

## 🛣️ Production roadmap (planned, not built)

```mermaid
flowchart LR
    P0[P0 Identity, RBAC, durable DB] --> P1[P1 Validated RCC model] --> P2[P2 Read-only SIEM and EDR] --> P3[P3 LLM safety and observability] --> P4[P4 Approval-gated response]
```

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
- `GROQ_API_KEY`: secret API key (server-side only)
- `GROQ_MODEL`: optional model identifier; default is `openai/gpt-oss-20b`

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

See [`DEPLOYMENT.md`](DEPLOYMENT.md).

## 🗺️ Repository map

```text
.
├── .github/workflows/ci.yml
├── configs/                    # Frozen experiment configurations
├── documentation/              # Research, audit, deployment and operations docs
├── experiments/                # Experiment runners and analysis utilities
├── manuscript/                 # Manuscript-related README / submission notes
├── product/
│   ├── api/main.py             # FastAPI app + research console endpoints
│   ├── web/                    # Research console and SOC workspace frontend
│   └── workspace/              # Workspace API and RCC runtime bridge
├── results/
│   ├── metrics/                # Curated result/decision artifacts
│   ├── submitted_archives/     # Original submitted experiment archives
│   ├── submitted_outputs/      # Extracted archive contents
│   └── figures/                # Research diagrams and figures
├── src/triage_assure/          # Research implementation
├── tests/                      # Research and product tests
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

> [!WARNING]
> **This repository is not approved for live SOC alert ingestion or automated incident response.**

- No live SIEM/EDR ingestion connector is included.
- No live threat-intelligence verification is claimed.
- The demo risk score is a transparent text/severity heuristic, not a calibrated probability.
- No fitted deployable RCC/AP-RDC model/calibration bundle is included in this snapshot.
- The application does not provide complete production authentication, RBAC or tenant isolation.
- Response actions are not executed. Analyst recommendations remain proposals requiring human approval.
- Do not submit confidential, regulated or customer security data to a publicly accessible demo.
- Review CORS, access control, secrets, database durability, retention, logging and provider data handling before any broader deployment.

## 📚 Documentation index

| Document | Description |
|---|---|
| [`DEPLOYMENT.md`](DEPLOYMENT.md) | Render and local deployment instructions |
| [`MODEL_DEPLOYMENT.md`](MODEL_DEPLOYMENT.md) | RCC/AP-RDC model bundle requirements |
| [`PRODUCTION_READINESS_AND_DEPLOYMENT.md`](PRODUCTION_READINESS_AND_DEPLOYMENT.md) | Production gates and hardening plan |
| [`PRODUCTION_RELEASE_STATUS.md`](PRODUCTION_RELEASE_STATUS.md) | Implemented vs. not implemented release status |
| [`PRODUCT_RELEASE_NOTES.md`](PRODUCT_RELEASE_NOTES.md) | Product workspace release notes |

## 📝 Citation, authorship and licensing

Use the authorship, acknowledgement and citation details approved by the responsible research author and project guide. Do not infer authorship from repository packaging. The repository does not assert a blanket open-source license or permission to redistribute every upstream dataset/model. Review source-data licenses, third-party model terms and institutional requirements before public redistribution. See `documentation/SUBMISSION_DOSSIER.md` and `manuscript/README.md`.

<img src="https://capsule-render.vercel.app/api?type=waving&color=gradient&customColorList=6,11,20&height=110&section=footer" width="100%" alt=""/>
