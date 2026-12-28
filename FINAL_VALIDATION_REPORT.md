# TriageAssure — Updated Delivery and Validation Report

Generated: 2026-12-28

## Included deliverables

- Original research source tree, frozen configurations, result artifacts, figures, notebooks, manuscript sources and documentation.
- FastAPI research-console backend and responsive company-style dashboard under `product/`.
- Dockerfile and Compose file for local container deployment.
- API endpoints for health, overview, experiment registry, metric listing and safe metric-file retrieval.
- SHA-256 manifest for packaged project files.

## Fresh validation performed in this environment

### Automated tests
The following test files were run independently and completed successfully:

| Test file | Result |
|---|---:|
| `tests/test_all.py` | 61 passed |
| `tests/test_investigators.py` | 9 passed |
| `tests/test_equations.py` | 14 passed |
| **Total** | **84 passed** |

`tests/test_extensions.py` did not complete within the execution window; it is not marked passed. A combined pytest invocation also timed out after displaying 84 passing tests, so the three successful independent runs above are the authoritative fresh test evidence.

### API and frontend smoke checks
The FastAPI test client returned HTTP 200 for `/`, `/api/health`, `/api/overview`, `/api/experiments`, and `/api/metrics`.

## Experiment status — do not confuse existing outputs with fresh reproduction

The repository already contains 89 files in `results/metrics/` (CSV and compressed CSV artifacts). The original project completion report records its own historical status and declared unmet criteria. Those prior records have been preserved, not rewritten as new independent results.

| Work item | Honest status in this delivery |
|---|---|
| Fresh full CPU reproduction | Not completed in this environment; full test/stage execution exceeded available execution window |
| Experiments 8 and 17llm with specified real language models | Not run; requires suitable GPU resources and model downloads |
| Optional Experiment 4 across all AIT-ADS scenarios | Not run; source guide says the supplied stage was only tested on artificial-format files; required dataset not present locally |
| Manuscript declarations and final author review | Not completed; requires author/guide confirmation and independent review |
| Frontend/backend implementation | Local research-console prototype implemented and API smoke-tested |
| Production deployment | Not performed; no hosting account, domain, production secrets, database or deployment approval was supplied |

## Research integrity notes

- No synthetic or scripted-stand-in output is labelled as a real-LLM result.
- Existing result files are presented as existing project artifacts, not fresh reproductions.
- The UI explicitly labels evidence status and pending work.
- The dashboard is a research observability console, not a production SOC platform. It does not yet include live SIEM connectors, analyst authentication/SSO, PostgreSQL persistence, tenant isolation, incident-response execution, or production security hardening.
- Do not submit the manuscript until the guide/author completes declarations, reviews AI-use disclosure, confirms contributions, and obtains independent statistical review of proofs.

## Local run

```bash
python -m pip install -r product/requirements.txt
python -m uvicorn product.api.main:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000`; API docs are at `/docs`.

Container option:

```bash
docker compose -f product/compose.yaml up --build
```

## Reproduction guidance

Use Python 3.11+ as specified by the execution guide. Follow `documentation/EXECUTION_GUIDE.md` and retain the frozen configurations, model names, prompts, seeds and limits. The execution guide specifies T4 x2 and internet access for Experiment 17llm; its timing is unmeasured and it describes a two-model download of roughly 16 GB each. Do not alter the protocol after inspecting results without recording a deviation.
