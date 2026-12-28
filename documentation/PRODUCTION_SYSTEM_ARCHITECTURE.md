# TriageAssure — target production system architecture

## Service topology

```mermaid
flowchart TB
  Analyst[Security analyst / SOC lead] --> Edge[WAF + TLS + rate limiting]
  Edge --> Identity[OIDC / SSO identity gateway]
  Identity --> API[FastAPI application API]
  API --> AuthZ[RBAC + tenant policy enforcement]
  AuthZ --> Orchestrator[Investigation orchestrator]
  Orchestrator --> Evidence[Typed evidence normalizer]
  Evidence --> Provenance[Lower / upper provenance graph]
  Provenance --> RCC[RCC robust likelihood engine]
  RCC --> Cert[AP-RDC certificate + risk ledger]
  Orchestrator --> LLM[External LLM inference endpoint]
  Orchestrator --> Connectors[Read-only SIEM / EDR / TI connectors]
  API --> DB[(Managed PostgreSQL)]
  API --> Audit[Append-only audit / evidence store]
  API --> Telemetry[Metrics, traces, security events]
  Cert --> Policy[Deterministic policy gate]
  Policy --> Human[Human approval / escalation]
  Human -. no execution in current release .-> Disabled[Response execution disabled]
```

## Trust boundaries and invariants

- All alert text, logs, command lines, retrieved pages and model outputs are untrusted data. They are never executable instructions.
- LLM output is advisory. It cannot issue a certificate, override a deterministic gate, change tenant scope or execute a response action.
- RCC/AP-RDC operates only on typed outcomes and explicit provenance graphs. Repeated evidence is not assumed independent.
- EMPTY and ERROR outcomes are not benign corroboration.
- Certification is conditional on the fitted model, calibration and validity of the lower/upper provenance bracket.
- Human approval is mandatory. No containment, blocking, deletion or remediation API is present.
- Every future data query must be tenant-scoped server-side; a tenant ID supplied by a browser is never trusted as authorization.

## Current implementation vs target

| Layer | Current package | Required before live SOC |
|---|---|---|
| Web workspace | Analyst UI and incident workflow | Accessibility, browser E2E and operational UX review |
| API | FastAPI routes | Authenticated identity, route-level RBAC and rate limits |
| RCC/AP-RDC | Runtime bridge to research classes; validated artifact required | Owner-supplied fitted artifact, independent calibration validation and source-specific provenance review |
| LLM | Optional OpenAI-compatible chat endpoint | Real provider test, data governance, prompt-injection evaluation and provider SLA |
| Persistence | SQLite prototype | PostgreSQL repository, tenant keys, migrations, backup/restore and retention |
| Audit | Application event table | Append-only tamper-evident audit and tenant-scoped access |
| Connectors | Manual/synthetic input | Read-only SIEM/EDR ingestion, replay protection and source verification |
| Response | Disabled | Separate approved execution service, policy controls, idempotency and rollback |

The diagram describes the target architecture; it must not be read as a claim that every target service is already implemented.
