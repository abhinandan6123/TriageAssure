# TriageAssure

**Counting Is Not Corroboration: Robust Alert Closure Under Redundant Evidence and Uncertain Provenance**

TriageAssure is an academic research prototype for security-alert triage. It studies how redundant observations and uncertain evidence provenance affect alert closure, with **Robust Component Closure (RCC)** and **AP-RDC** as the central research framework.

This repository contains the research implementation, experiment configurations and runners, automated tests, submitted result archives, curated metric outputs, figures, documentation, a FastAPI-based read-only research console, and an interactive AI-assisted SOC workspace prototype.

> **Project status: Completed (owner-confirmed).** This is a research-code and evidence repository, not a production Security Operations Center (SOC) product. The web console visualizes submitted research artifacts; it does not ingest live SIEM telemetry or execute incident-response actions.

## What is included

| Area | Contents |
|---|---|
| `src/triage_assure/` | RCC/AP-RDC implementation, provenance, risk, certification and investigator modules |
| `experiments/` | Experiment runners, analysis scripts and figure-generation utilities |
| `configs/` | Experiment configurations and data-integrity metadata |
| `tests/` | Unit, integration-style and audit tests |
| `documentation/` | Mathematical specification, audits, deviations, reproducibility and submission dossier |
| `results/metrics/` | Curated CSV/CSV.GZ/JSON result and decision files |
| `results/submitted_archives/` | Original submitted experiment ZIP archives |
| `results/submitted_outputs/` | Extracted copies of submitted archive contents, preserving source paths |
| `results/figures/` | Research diagrams and experiment figures, including Exp4, Exp8 and Exp17llm evidence summaries |
| `product/` | FastAPI research API, research dashboard, and interactive AI-assisted SOC workspace prototype |
| `render.yaml` | Render deployment blueprint for the research console |

## Quick start — research environment

Python 3.11+ is recommended. Create and activate a virtual environment, then install the project dependencies:

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python run_all.py --smoke
```

Read [`documentation/EXECUTION_GUIDE.md`](documentation/EXECUTION_GUIDE.md) before running a full experiment. Full stages can require external datasets, model downloads, long CPU/GPU runs and substantial storage. Keep frozen configurations and seeds unchanged when reproducing reported results; record deviations explicitly.

## Quick start — product workspace

```bash
python -m pip install -r product/requirements.txt
python -m uvicorn product.api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/workspace` for the interactive analyst workspace, `http://127.0.0.1:8000` for the research console, and `/docs` for API documentation. The workspace supports incident creation, transparent demo triage, coordinated specialist-agent workflow, optional OpenAI-compatible LLM assistance, analyst decision recording and audit history. See [`product/workspace/README.md`](product/workspace/README.md) for configuration and limitations.

## Quick start — research console

```bash
python -m pip install -r product/requirements.txt
python -m uvicorn product.api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`. Interactive API documentation is available at `/docs`.

The console exposes:
- `/api/health` — service health and version
- `/api/overview` — counts of metric files, submitted outputs, figures and archives
- `/api/experiments` — experiment registry with links to matching evidence files
- `/api/metrics` — metric, extracted-output, figure and archive inventory
- `/api/evidence/{category}/{path}` — safe file retrieval for indexed evidence
- `/api/archive/{filename}` — original submitted ZIP downloads

## Deployment

A Render blueprint is provided in [`render.yaml`](render.yaml). The service runs the FastAPI research console and serves the static dashboard from the same origin.

This deployment is **not** a hosted LLM inference service. The real-model experiment runners are separate research workflows (see `requirements-llm.txt` and `experiments/run_experiment8.py`, `experiments/run_experiment17.py`). They require the configured model weights, data access and suitable compute. A Render free CPU web service is not an appropriate host for GPU model inference. Do not expose model credentials or private alert data in a public deployment.

For local Docker deployment:

```bash
docker compose -f product/compose.yaml up --build
```

See [`DEPLOYMENT.md`](DEPLOYMENT.md) and [`product/README.md`](product/README.md).

## Evidence and interpretation

The submitted evidence is preserved in four source archives under `results/submitted_archives/`. The archives are also extracted under `results/submitted_outputs/` for direct inspection and indexing by the dashboard. Curated files from the comprehensive result package are stored under `results/metrics/`.

Figures 12–14 are derived from the submitted Exp4, Exp8 and Exp17llm files. In particular, the Exp8 and Exp17llm submitted cleaned CSVs are very small (the supplied Exp8 tables contain 12 rows across files; the supplied Exp17llm compressed table contains 4 rows). Their figures are therefore **descriptive artifact summaries**, not statistically powered model-performance claims. The project owner's completion and independent-verification statement is recorded in the completion report; packaging did not rerun these model experiments.

An experiment being marked **Completed** means its project work was closed out. It does not mean every measured hypothesis, decision criterion or model comparison was positive. Raw decision artifacts—including the Exp4 decision JSON—are preserved unchanged.

## Research integrity and limitations

- No missing experiment outputs are fabricated.
- Submitted archives are retained byte-for-byte; extracted copies are provided for convenience.
- Existing result files are distinguished from fresh reproduction performed during packaging.
- Experiment outcomes and project-completion status are separate.
- The research console remains a read-only research observability tool. The new analyst workspace is an interactive product prototype, not yet a production SOC platform.
- A manuscript source file is not included in this repository snapshot; the submission dossier and supporting research documentation are included. Final paper submission still requires the responsible author/guide's review and approval.

## Citation and authorship

Use the authorship and citation information supplied by the responsible research author. Do not infer authorship from repository packaging or commit history. See `documentation/SUBMISSION_DOSSIER.md` and `manuscript/README.md`.

## License and data

No blanket open-source license or dataset redistribution permission is asserted by this package. Review upstream dataset/model licenses and add the appropriate repository license before public redistribution if required.
