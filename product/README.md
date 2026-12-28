# TriageAssure Research Console

FastAPI backend and responsive static dashboard for inspecting submitted TriageAssure research artifacts.

## Local run

```bash
python -m pip install -r product/requirements.txt
python -m uvicorn product.api.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. API docs: http://127.0.0.1:8000/docs.

## API routes

- `GET /api/health`
- `GET /api/overview`
- `GET /api/experiments`
- `GET /api/metrics`
- `GET /api/evidence/{category}/{path}` for `metrics`, `outputs` or `figures`
- `GET /api/archive/{filename}` for original submitted ZIPs

The API only serves files from the designated results folders and rejects path traversal. It is intended for a read-only research demo.

## Scope

This is not a production SOC platform or a hosted LLM inference service. It does not ingest live SIEM events, authenticate analysts, persist cases, provide tenant isolation or execute response actions. LLM experiment execution remains in the research runner workflows and requires separate model/runtime resources.

## Production hardening

Before handling sensitive data or production traffic, add authentication/SSO, authorization, tenant isolation, audit logging, secure headers, rate limits, secret management, persistent storage, monitoring, backups and a security review.
