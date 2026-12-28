# TriageAssure — production hardening and deployment guide

## Release status

This is a locally testable, production-oriented engineering candidate. It is **not approved for live SOC alert ingestion or automated response**. The repository contains the research algorithms and experiment evidence but does not contain a validated deployable fitted RCC/AP-RDC model bundle, a tenant-aware persistent data layer, an identity provider configuration, or live SIEM/EDR credentials. The application must fail closed where these are absent.

## Research engine bridge

`product/workspace/rcc_runtime.py` is the live bridge to the actual `triage_assure.risk_model.LatentClassModel`, `triage_assure.provenance` graph construction, and `triage_assure.certify.Certificate` implementation. The endpoint is:

- `GET /api/workspace/research-engine`
- `POST /api/workspace/incidents/{incident_id}/research-certificate`

It requires a model-owner validated NPZ file configured through `TRIAGEASSURE_RCC_MODEL_PATH`. Required fields:

- `logW`: finite log-probability tensor shaped `(2, Z, tiers, 4)`
- `logPz`: finite log-probability matrix shaped `(2, Z)`
- `prior_logit`: finite scalar
- `model_version`, `validation_status`, `dataset_fingerprint`, `calibration_id`, `calibration_status`: scalar strings

Both validation status fields must equal `validated`; distributions must normalize. This is a schema and integrity gate, not a substitute for independent model validation. The package deliberately does not ship a fabricated model artifact. The included runtime test fixture is synthetic and test-only.

Observation outcomes: `0=MALICIOUS_IND`, `1=BENIGN_CORROB`, `2=EMPTY`, `3=ERROR`. EMPTY and ERROR remain distinct and are never recoded as benign. The current AP-RDC bridge uses the research certificate implementation’s tier-0 channel; do not submit mixed-tier observations until a tier-aware certificate path is designed and validated. The API derives the lower graph from exact event IDs and the upper graph from event-ID or temporal overlap. Review this provenance policy against the actual SIEM source semantics before relying on a certificate. The returned certificate is conditional on the fitted model, calibration, and provenance bracket; it is not response authorization.

## External services and secrets

LLM provider variables:

- `TRIAGEASSURE_LLM_BASE_URL`
- `TRIAGEASSURE_LLM_API_KEY`
- `TRIAGEASSURE_LLM_MODEL`

Do not commit keys or paste them into source control. Configure them in your deployment provider's secret manager. A configured URL is not proof of a healthy provider; execute a real integration smoke test with sanitized data before enabling analysts.

The current workspace persistence remains SQLite. The default `/tmp` path is ephemeral on many hosting services. **Do not use it for production records.** Before live deployment, implement and test a PostgreSQL-backed tenant-scoped repository, migrations, backups, restore drills, retention controls and encryption. A managed database URL alone does not migrate the current SQLite implementation.

## Identity, RBAC and tenant isolation gate

The current workspace endpoints do not yet enforce authenticated user identity, role-based authorization or tenant-scoped queries. Place the app behind a correctly configured SSO/OIDC access proxy for a private local evaluation only; this does not itself provide application-level tenant isolation. Before any real alert data is accepted, implement and independently test: user/session identity propagation, analyst/admin/auditor roles, deny-by-default route permissions, tenant ID on every incident/evidence/audit/run row, tenant filters on every read/write, cross-tenant negative tests, CSRF/session protections, rate limits, secret rotation, immutable audit storage and security review.

## Deployment sequence

1. Run local tests and the workspace on synthetic alerts only.
2. Supply and validate the fitted model bundle; run independent certificate fixtures and compare to research reference tests.
3. Configure an external LLM provider secret and verify timeouts, error handling, data handling terms and prompt-injection resilience.
4. Replace SQLite with a managed PostgreSQL repository and verify persistence/recovery.
5. Complete SSO, RBAC, tenant isolation and penetration testing.
6. Add SIEM/EDR integrations with read-only scopes first; verify source provenance and event identity.
7. Only after formal approval, design narrowly scoped response actions with approval gates, idempotency, rollback and independent verification. No response actions are enabled in this release.

## Local run

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -r product/requirements.txt
$env:PYTHONPATH = "src;."  # Windows PowerShell
python -m uvicorn product.api.main:app --reload
```

Open `http://127.0.0.1:8000/workspace`. On macOS/Linux set `PYTHONPATH=src:.` before launching. Use only synthetic or sanitized alerts until all gates above are complete.
