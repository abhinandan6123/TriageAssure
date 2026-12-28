% TriageAssure Checkpoint Report

# 1. Verdict

RCC is verified and unchanged. AP-RDC with finite sets works and is verified. The new part is a calibrated parameter region with a certified maximum. It has the coverage that RCC+ lacks, but it closes about half as many alerts. When the evidence model is right, RCC+ made almost no wrong certificates among its closures either, so the region brought no visible gain in safety there. It met three of its six declared criteria and missed three. It does not protect against a changed threat, and on real alerts it certified nothing.

| Checkpoint | Evidence | State |
|---|---|---|
| 1 Code audit | Module and equation map, Section 2 | Passed |
| 2 RCC verification | Equal to exhaustive enumeration, independent code in tests/audit_reference.py | Passed |
| 3 Finite AP-RDC | Same check over sets of parameter vectors and allowances | Passed |
| 4 Parameter region | Coverage 95.0 to 98.8% in ten cells, 240 training samples each | Passed. Coverage among closures missed with 60 and 120 campaigns |
| 5 Likelihood bounds | Two-sided allowance proved and tested. Violations counted in 13 worlds | Passed as mathematics. Of little practical use |
| 6 Certified optimisation | 0 of 180 bounds beaten by 20,000 random points and local search | Passed |
| 7 Synthetic experiments | Experiments 18, 19, 20 and 22, criteria hashed before the run | Completed. 3 of 6 criteria met |
| 8 Real alerts | Experiment 21, split by host and hour, overlap excluded by an assertion | Completed. No alert certified |
| 9 Final audit | 162 tests passed, limits in Section 8 | Completed, except for language models |

**Archive.** Your message says that an existing implementation is the basis. This work continues the code developed in this conversation. Your original Phase 2 ZIP was never attached, so it could not be compared.

# 2. Module and equation map

Numbers refer to the IEEE manuscript.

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

# 3. Your corrections M-01 to M-13

| Item | Your finding | State now |
|---|---|---|
| M-01 | Define the generative process; ρ concerns indications | Done in Section 4.1 |
| M-02 | Keep latent state and its values apart | Already consistent in the IEEE version |
| M-03 | Scope of the sufficiency proposition | The IEEE version no longer contains it |
| M-04 | Conditions for a finite λ | Done: 0 < θ < 1 |
| M-05 | Restrict the claim about counts | Already restricted to guarantees for all investigators |
| M-06 | Ceiling; necessary, not sufficient | Done |
| M-07 | Refinement and transitive links | Done in Section 4.3 |
| M-08 | Filtration, policy, stopping time | Done in A4 and Theorem 2 |
| M-09 | Complexity O(N²) | Done; the paper also keeps the sharper count |
| M-10 | Enumeration tests in the archive | Present: tests/test_audit.py and tests/test_region.py |
| M-11 | Show the derivatives in the proof on the coarsest grouping | Done; both match your formulas |
| M-12 | Refits are not a confidence region | Done, and replaced by a region with measured coverage |
| M-13 | Measure the recalibration error | Done: exact without recalibration (1.4e-15); with Platt scaling 0.2 points on average, 1.9 at most, and 38% of query values become slightly negative (lowest -0.013) |

# 4. Points in the prompts that I did not follow

| Place in your prompts | Problem | What I did |
|---|---|---|
| Stage 1, Theorem 2 "core argument" | It leaves out one assumption: the grouping must not depend on the threat. Without it the bound can fail (27.8% attacks at a 6% limit) | Kept assumption A3 |
| Stages 2 and 3, proof of the closure theorem | The posterior given the history alone is not bounded on the event "bracket holds", because that event depends on the unknown grouping | The proof conditions on the evidence and the true grouping |
| Stage 3, Equation (24) | The chi-square limit is not valid here: the likelihood is composite, alerts share campaigns, and κ can lie on its boundary | Critical value from a bootstrap of campaigns |
| Stage 4.1, Section 3.3 | "Ratio at most exp(δ)" bounds one side only. A certificate needs both sides, because the attack and the benign likelihood both enter | Two-sided bound, allowance 2δ per block |
| Stage 2, Equation (4) | A union over graph variants can be solved by one wider bracket only if the variants are nested | The cautious bracket of Experiment 12 is such a superset |
| Stage 4.2, prevalence of 1% | At a 4% limit such alerts could be closed before any evidence is seen | 5%, 20%, 30% and 50% are tested |
| Stage 4.2, "calibration" of all methods | Certified values are upper bounds and not probabilities, so calibration error is undefined for them | Reported for probability models only |

# 5. What was verified

| Statement | How it was checked | Kind of evidence |
|---|---|---|
| RCC gives the exact worst case | Dynamic programme against enumeration of all partitions | Proof and test |
| Finite AP-RDC gives the exact worst case | Enumeration over parameter vectors and partitions | Proof and test |
| Allowance 2δ per block | Proof, with an example that attains the factor 2 | Proof |
| Pairs and triples have no selection bias (Proposition 3) | Proof and 30,000 simulated alerts | Proof and test |
| The region covers the truth in 95% of samples | Measured in Experiment 18. The theory is asymptotic | **Measurement only** |
| The certified maximum is an upper bound | Interval arithmetic argument, and 180 attacks by random and local search | Proof and test. The code has a margin of 1e-9 and no formal rounding control |
| Closures stay below 4% attacks | Simulation | **Measurement only** |

# 6. Results of the new experiments

**Declared criteria.** They were written to configs/experiment18_22.json, and its hash was recorded before the run.

| Criterion | Result | Verdict |
|---|---|---|
| C1. Coverage reaches 95% in all ten cells | 95.0 to 98.8% | Met |
| C2. At least 95% of closures come from samples whose region holds the truth | 89% with 60 and 85% with 120 campaigns, 100% from 250 on | **Missed** |
| C3. At most 5% of closures have a certified risk below the true posterior | At most 1.0% | Met |
| C4. Upper limit of the attack share at most 4% in the matched worlds | 4.02% at α = 0.25 with budget | **Missed** |
| C5. The region closes at least half as many alerts as RCC+ | 46% and 54% in two experiments | **Missed** |
| C6. No certified bound is beaten, at most 5% of alerts stop at the node limit | 0 of 180, and 0.1% | Met |

The miss of C4 is narrow and rests on few closures. The oracle, which knows the grouping and the parameters, has an upper limit of 4.06% there. The verdict stays "missed", because the rule was fixed in advance. C2 rests on 20 training samples per size. The regions of three samples missed the truth, two with 60 campaigns and one with 120. None of their closures had a certified risk that was too low.

**Effect of training size (ρ = 0.75, α = 1, 300 test alerts, 20 replicates).** "Too low" is the share of all alerts whose certified risk lies below the true posterior.

| Campaigns | RCC closed (%) | too low (%) | RCC+ closed (%) | too low (%) | Region closed (%) | too low (%) | Region with budget, closed (%) |
|---|---|---|---|---|---|---|---|
| 60 | 16.4 | 10.5 | 10.4 | 0.3 | 1.7 | 0.0 | 2.8 |
| 120 | 16.1 | 10.0 | 12.4 | 1.0 | 2.4 | 0.0 | 4.3 |
| 250 | 15.4 | 8.6 | 12.6 | 0.8 | 3.8 | 0.0 | 7.6 |
| 500 | 15.4 | 5.8 | 13.4 | 0.5 | 6.2 | 0.0 | 11.4 |
| 1,000 | 14.7 | 4.2 | 13.5 | 0.8 | 8.1 | 0.0 | 13.8 |

**Main findings.**

1. RCC+ covers the truth less often as data grow, because its estimator is biased. The region does not have this fault.
2. In the matched worlds the all-links rule keeps the average share of attacks low, but 4.6 to 15.9% of its closures have a certified risk that is too low. For RCC the range is 1.1 to 14.3%, for RCC+ 0.1 to 0.6%, for the region at most 1.0%. RCC+ and the region are therefore equally reliable for closed alerts here. After a change of base rate or stealthier attacks the region had fewer wrong certificates (24% against 66%, and 40% against 72%), which is still far too many.
3. The region covers sampling error only. With benign-looking attacks its closures contain 5.2% attacks, with decoys 6.7%.
4. An allowance of δ = 0.1 together with the region leaves 2.2% closures. This is safe and not useful.
5. The fit test is weak. It rejects 10% of correct models with 60 campaigns at a nominal 1%, and only 0.8% of the wrong mixture models with 500 campaigns.
6. The region costs 0.7 s per alert with 14 answers in the median. One instance with 40 answers ran for more than four minutes and stopped at the node limit. Its bound is still valid.

**Real alerts.** Of 80 fits, 34 had too few linked pairs, 36 were rejected and 10 were valid. The region closed nothing. RCC closed 217 alerts with 16 attacks. All 16 came from models that the check calls invalid, and so did 164 of the 217 closures. The answer "model invalid" is therefore the useful part on these data. I noticed this after the run, and the same alerts recur between splits, so it is a hypothesis to test and not a result.

# 7. Final audit, items A to L

| Item | Finding |
|---|---|
| A. RCC functionality verified | Likelihood, bracket, exact maximum, decision rule |
| B. AP-RDC implemented | Finite sets, calibrated region, allowances for model error and for grouping, risk budget, certified maximum, states "certified close", "investigate" and "model invalid" |
| C. Mathematical properties verified | Section 5 |
| D. Tests passed | 162 of 162 |
| E. Tests failed | None in the final run. While the new module was written, one independent test failed because its reference point was an impossible model with a negative probability. The test was corrected before the freeze |
| F. Experiments executed | 1 to 3, 5 to 7, 9 to 22, and the additions 5b, 11b and 13b |
| G. Not executed | Experiment 4 (eight AIT-ADS scenarios), Experiment 8 and the language-model part of Experiment 17 |
| H. Limitations | Section 8 |
| I. Complexity | Exact grouping: N states and at most N² pairs, polynomial for single observations. Region search: exponential in the worst case, cut off at 20,000 nodes |
| J. Reproducibility | Six stored jobs were run again and all 145 rows agreed. The headline values were recomputed from the raw files with separate code. Execution guide. The new stage is run_all.py --stages exp18, about 100 minutes on two cores |
| K. Remaining risks | Changed threats, falsified identifiers, dependence of grouping on threat, no labelled closures from a real centre |
| L. Manuscript sections supported | 4 to 6 by proofs and tests, 8.1 to 8.9 by stored results. The section on language models has no results |

# 8. Limits

1. All safety results come from simulated alerts. The real alerts show transfer and repetition only.
2. The coverage of the region is measured in one family of simulators. It assumes that identifiers are equally visible on malicious and benign results.
3. The region was not placed behind the scripted investigators, and it was not tested with adaptive questions. The closure theorem covers adaptive questions, but this combination was not run.
4. Allowances were tested as constants. A learned likelihood neighbourhood that changes with the evidence was not built.
5. No method here is robust to an arbitrary shift.
6. Experiments 19 and 20 have 20 replicates of 300 alerts. They separate 1% from 4% attacks, but not methods that differ by about one point.

# 9. Next step

The next result that would change the paper is the language-model experiment. The notebook is ready and needs a GPU session on Kaggle. After that, a few hundred closed alerts with verified labels from one organisation are needed. More simulation will not answer the main objection of a reviewer.
