# TriageAssure AI SOC Workspace

This workspace extends the completed RCC/AP-RDC research repository with an interactive analyst application and guarded multi-agent workflow.

## Current implemented capabilities
- Create and persist incidents in a local SQLite database.
- Alert triage with a transparent, explicitly non-calibrated demo baseline.
- Multi-agent workflow simulation: Alert Analyst, Evidence Investigator, RCC/AP-RDC Specialist, Challenger and Response Planner.
- Optional OpenAI-compatible chat-completions LLM integration.
- Analyst decision recording and incident audit history.
- Existing research console remains available at `/`; interactive workspace is `/workspace`.
- API endpoints are under `/api/workspace`.

## LLM configuration
Set these environment variables on the server (never commit secrets):
- `TRIAGEASSURE_LLM_BASE_URL` (provider base URL, or full `/chat/completions` URL)
- `TRIAGEASSURE_LLM_API_KEY`
- `TRIAGEASSURE_LLM_MODEL`

Compatible hosted endpoints can be used. The LLM is optional; the app works in deterministic demo mode without it.

## Important research and safety boundary
The application detects the presence of the RCC/AP-RDC source modules but does not claim a formal research certificate from alert text. A valid RCC/AP-RDC certificate requires the correct fitted model, typed observation encoding, provenance graphs and calibration inputs. Until those are wired and validated, the specialist agent reports that certification is unavailable rather than inventing a score.

This release is a demonstrable research/product prototype. It does not connect to live SIEM/EDR systems and has no live containment, deletion, blocking or other response execution tools. Do not submit confidential production alerts to a publicly accessible demo. Before production use, implement authentication/SSO, authorization, tenant isolation, durable managed database, secret rotation, rate limiting, monitoring, backups, security testing and a formal integration review.

## Run locally
```bash
pip install -r product/requirements.txt
uvicorn product.api.main:app --reload
```
Open `http://127.0.0.1:8000/workspace` and `/docs`.
