# Deployment — TriageAssure Research Console

## Render

The root `render.yaml` defines one Python web service. The FastAPI application serves both the API and the static frontend, so the dashboard and API share one origin.

Blueprint settings:
- Runtime: Python
- Build: `pip install -r product/requirements.txt`
- Start: `python -m uvicorn product.api.main:app --host 0.0.0.0 --port $PORT`
- Health check: `/api/health`

After pushing to the configured `main` branch, confirm the Render deploy succeeds. Then test:

1. `/` — dashboard loads with styling.
2. `/api/health` — JSON status is `ok`.
3. `/api/overview` — evidence and archive counts are non-zero.
4. `/api/metrics` — lists metric, extracted-output, figure and archive entries.
5. Open one evidence link and download one submitted ZIP from the Evidence Library.

A free web service may sleep when idle; the first request after inactivity can be delayed.

## Local verification

```bash
python -m pip install -r product/requirements.txt
python -m uvicorn product.api.main:app --host 127.0.0.1 --port 8000
```

Visit `http://127.0.0.1:8000`, then test `/api/health`, `/api/overview`, `/api/experiments` and `/api/metrics`.

## Important: dashboard deployment is not LLM deployment

The Render service hosts the read-only research console. It does not load the experiment LLM weights or expose model inference. The model-backed experiment runners are separate workflows:

- `experiments/run_experiment8.py`
- `experiments/run_experiment17.py --llm`
- `requirements-llm.txt`

Those workflows require compatible model weights, data, model/provider access and suitable GPU resources. Do not put API tokens in Git. Use a secret manager/environment variables in the selected model-serving environment. A free CPU Render web service is not suitable for hosting a large GPU model.

## Production limitations

The console is not a production SOC service. Before exposing sensitive operational data, implement authentication, authorization, tenant isolation, audit logging, rate limiting, secure headers, monitoring, backup/retention policies and a security review.


## AI SOC Workspace
The same FastAPI service also serves the interactive workspace at `/workspace` and workspace APIs under `/api/workspace`. Configure the optional LLM provider using server-side environment variables `TRIAGEASSURE_LLM_BASE_URL`, `TRIAGEASSURE_LLM_API_KEY`, and `TRIAGEASSURE_LLM_MODEL`. Do not commit credentials. The default SQLite path is `/tmp/triageassure_workspace.db`; data on ephemeral hosts may be lost on restart/redeploy. Use a managed persistent database before relying on production records. This release is a prototype: no live SIEM/EDR connector or response execution is enabled, and its demo risk heuristic is not an RCC/AP-RDC certificate.
