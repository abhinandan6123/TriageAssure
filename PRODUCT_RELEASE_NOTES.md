# TriageAssure Product Workspace — Integration Release

This release adds an interactive AI-assisted cybersecurity analyst workspace while preserving the original research console and research artifacts.

## Added
- `/workspace` interactive analyst interface.
- `/api/workspace/*` incident, triage, agent-run, analyst-decision and audit APIs.
- SQLite-backed local incident/audit persistence.
- Specialist-agent orchestration workflow with guarded research specialist and challenger.
- Optional OpenAI-compatible LLM chat-completions integration through server-side environment variables.
- Workspace API lifecycle tests.

## Verification performed for this package
- Python compilation checks passed for the added product and test modules.
- Workspace API smoke test: health, workspace page, status, incident creation, analysis, agent run, decision recording and audit retrieval passed.
- `tests/test_workspace_api.py`: 3 passed.

## Explicitly not claimed
- This is not a production SOC deployment.
- The current risk score is a transparent demo heuristic, not a calibrated probability.
- The application does not yet calculate formal RCC/AP-RDC certificates in the interactive workflow. The fitted model and typed observation/provenance/calibration inputs must be connected and validated first.
- No live SIEM/EDR connectors or response execution tools are enabled.
- LLM integration is optional and requires a configured provider.
- SQLite data on an ephemeral Render filesystem is not durable across all restarts/redeploys.

See `product/workspace/README.md` for configuration and security requirements.
