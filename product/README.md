# TriageAssure Product Services

This service serves two experiences from one FastAPI application:

- `/` — read-only research observability console.
- `/workspace` — interactive AI-assisted SOC analyst workspace prototype.
- `/docs` — API documentation.

## Workspace capabilities
Incident intake and persistence, transparent demo triage, coordinated specialist-agent workflow, optional OpenAI-compatible LLM assistance, analyst decision recording and audit history. Existing research artifacts remain available through the research console.

## Local run
```bash
python -m pip install -r product/requirements.txt
python -m uvicorn product.api.main:app --reload
```

## LLM configuration
Configure `TRIAGEASSURE_LLM_BASE_URL`, `TRIAGEASSURE_LLM_API_KEY`, and `TRIAGEASSURE_LLM_MODEL` as server-side environment variables. The key must never be committed or exposed to the browser. Without these values, the application runs in deterministic demo mode.

## Deployment limitations
The demo uses SQLite at `/tmp/triageassure_workspace.db` by default. This is suitable for local development, not durable production persistence on an ephemeral host. Configure a persistent managed database or durable disk before relying on records. Authentication, RBAC, tenant isolation, rate limits, monitoring, backups and a security review are required before handling real customer alerts. No live SIEM/EDR connectors or response execution are enabled.

The demo risk score is a transparent heuristic, not a calibrated probability. The application does not issue RCC/AP-RDC certificates until the fitted model and required typed observations, provenance graphs and calibration inputs are explicitly integrated and validated.
