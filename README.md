# TriageAssure

**Counting Is Not Corroboration: Robust Alert Closure Under Redundant Evidence and Uncertain Provenance**

TriageAssure is a research prototype for security-alert triage. It studies how redundant evidence and uncertain provenance affect alert closure, with Robust Component Closure (RCC) and AP-RDC as central research concepts. This repository contains the research implementation, experiment drivers, frozen configurations, tests, reproducibility documentation, and a FastAPI-based research observability console.

> **Research status:** This is an academic research prototype, not a production Security Operations Center (SOC) platform. The current dashboard visualizes available project artifacts; it does not connect to live SIEM systems or execute incident response.

## Repository layout

```text
src/                 Core TriageAssure research library
experiments/         Experiment runners and analysis utilities
configs/             Frozen experiment configurations
tests/               Automated tests and independent audit checks
documentation/       Execution, mathematical, audit and reproducibility docs
product/             FastAPI backend + responsive web dashboard
results/figures/     Selected figures used by the project
results/metrics/     Curated metrics area (raw outputs excluded by default)
notebooks            Optional notebook entry points
```

## Quick start — research code

Python 3.11 or newer is recommended. Create a virtual environment, then:

```bash
python -m pip install -r requirements.txt
python run_all.py --smoke
```

Read [`documentation/EXECUTION_GUIDE.md`](documentation/EXECUTION_GUIDE.md) before running full experiments. Experiments may download external data or models and can require substantial CPU/GPU time. Keep the frozen configurations, seeds, prompts, model identifiers and limits unchanged when reproducing reported results. Record deviations explicitly.

## Quick start — research console

```bash
python -m pip install -r product/requirements.txt
python -m uvicorn product.api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`; interactive API documentation is at `http://127.0.0.1:8000/docs`.

### Docker

From the repository root:

```bash
docker compose -f product/compose.yaml up --build
```

The container is suitable as a deployment starting point. Before exposing it publicly, review authentication, authorization, rate limiting, security headers, data access, logging, persistence, and hosting-specific configuration. Do not expose sensitive alert data in a public demo.

## Experiments and evidence

Experiment runners are in `experiments/`; configurations are in `configs/`. Use `python run_all.py --help` and the execution guide for supported stage names. The repository deliberately does not label unexecuted or partially validated experiments as complete.

See [`FINAL_VALIDATION_REPORT.md`](FINAL_VALIDATION_REPORT.md) for the exact fresh validation performed for this delivery. Existing result artifacts from earlier project work are not automatically equivalent to fresh reproduction.

## Current validation snapshot

- 84 tests passed across three independently completed test files in the recorded validation run.
- FastAPI smoke checks returned HTTP 200 for the home page and four API endpoints.
- Full CPU reproduction was not completed in the recorded environment.
- Real-model LLM experiments and the optional full AIT-ADS extension remain pending validation.
- The dashboard is a local research-console prototype; production SOC capabilities are out of scope for this snapshot.

These are dated validation facts, not a guarantee that every future commit or environment will reproduce the same results. Re-run CI and the documented experiment stages before making new claims.

## Data, attribution and licensing

Some external alert data is fetched at runtime. Review each dataset's terms and cite its source; do not commit third-party data unless its licence and redistribution terms permit it. The source project notes that the alert repository used for one experiment does not state a licence, so those files are not bundled.

No open-source licence is assigned in this repository snapshot. Unless the authors add an explicit licence, normal copyright restrictions apply. Confirm permission from all relevant authors before public release of manuscript files, figures, or third-party materials.

## Contributions and issues

Please open an issue to report a reproducibility problem, propose a documented change, or discuss an extension. Research changes should include the configuration, random seed, environment details, and evidence needed to reproduce the result.
