# Codebase audit
Scope: the code in this archive. The author's original Phase 2 ZIP was never supplied, so it could not be compared and nothing is claimed about it. Numbers refer to the IEEE manuscript. The full report is CHECKPOINT_REPORT.md.

| Module | What it does | Equation or statement in the paper | Finding of the audit | Action |
|---|---|---|---|---|
| evidence.py | Typed outcomes; an empty result is never benign | Section 3 | Correct | None |
| simulator.py | Copying and copula generators | Model (1) | Correct. Marginals do not change with ρ (tested) | None |
| provenance.py | Lower, upper and best-estimate links | Section 4.3 | Correct. The true grouping is reachable only through the policy "true" | None |
| connected_components.py | Components, features | Section 4.3 | Correct; equals a union-find reference | None |
| risk_model.py | Component likelihood, fit, oracle | Equations (1) to (3) | Likelihood correct, computed with log-sum-exp. **The fit on certain links is biased** (Experiment 16) | Frozen as baseline; new estimator in region.py |
| robust.py | RCC: exact maximum over groupings | Equation (4), Theorem 5 | Correct; equals plain enumeration | Frozen |
| certify.py | Finite sets, allowances, dual bound, risk budget, audits | Equation (5), Theorems 2 to 5, Propositions 2, 4 and 5 | Correct. **A set of refits is not a confidence region** | Frozen; wording corrected |
| selection_adjusted.py | Adjusted point estimator | Section 8.9 | Nearly unbiased, not exactly: its blocks condition on which other results are visible | Kept; exact pairs and triples in region.py |
| region.py | Calibrated region, certified maximum, three decision states | Section 5.3, Proposition 3 | **New** | Checkpoints 4 to 6 |
| baselines.py, calibration.py | Compared rules, Platt scaling | Section 7 | Correct | None |
| decision_value.py, scheduler.py | Value of a query | Archive only | Exact without recalibration. After recalibration the value is slightly incoherent; error now measured | Reported |
| arenas.py, investigators.py, llm_agent.py | Investigators behind a gate | Section 8.6 | Rule-based part verified; language models only rehearsed | None |
| real_alerts.py | Real alerts as answerable questions | Section 8.7 | Correct. All detectors share one channel, a simplification | Stated |
| checkpoint.py, run_all.py | Resumable runs | None | Correct | New stage exp18 |

RCC was kept as an independent baseline. The files robust.py, risk_model.py, connected_components.py, provenance.py, simulator.py, certify.py and baselines.py have the same hashes as in the last delivery. A test compares them, and a set of stored RCC bounds, on every run.
