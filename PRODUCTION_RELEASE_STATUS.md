# Production release status — TriageAssure

**Status: local evaluation candidate; not cleared for real SOC data.**

Implemented in this package:
- High-end analyst workspace and incident workflow.
- Optional OpenAI-compatible LLM request path (requires provider secrets and a live smoke test).
- Runtime adapter calling the actual RCC/AP-RDC research implementation when a validated model artifact is configured.
- Strict model bundle schema/normalization checks and fail-closed behavior.
- Typed observation outcomes and provenance bracket construction.
- Research-engine health endpoint and analyst-facing model availability status.
- Synthetic fixture tests for the adapter; the fixture is not a production model.

Not implemented / not proven:
- No fitted deployable RCC/AP-RDC model bundle is included in the uploaded source.
- No managed PostgreSQL repository or migration layer; current workspace persistence is SQLite.
- No application-level authentication, RBAC or tenant isolation.
- No live SIEM/EDR connector, threat-intelligence integration or source authenticity verification.
- No independently tested production LLM provider configuration.
- No live response execution (intentionally disabled).
- No penetration test, cross-tenant isolation test, backup restore drill or browser E2E test.

Do not use this release with confidential production security alerts. Complete every gate in `PRODUCTION_READINESS_AND_DEPLOYMENT.md` before production rollout.
