# TriageAssure Research Console

A responsive local research dashboard backed by FastAPI. It reads the project's existing result artifacts and exposes health, experiment registry, metric-file and overview endpoints.

## Run locally

```bash
python -m pip install -r product/requirements.txt
python -m uvicorn product.api.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs

## Important scope note

This is a research observability console, not a production SOC platform. It does not ingest live SIEM telemetry, authenticate analysts, persist cases, or execute automated response actions. The displayed experiment registry explicitly distinguishes existing files from freshly reproduced experiments. No synthetic alert results are presented as paper results.

## Production hardening still required

- Authentication / SSO and role-based access control
- PostgreSQL persistence and migrations
- Tenant isolation, audit logging, retention controls
- SIEM connectors, queueing, rate limiting and secret management
- Security review, threat modelling, monitoring, backups and deployment pipeline
- Integration tests against independently reproduced research engine outputs
