# TriageAssure Phase 2: decision report

> **Fourth update, 23 December 2026.** RCC was audited and AP-RDC was developed (APRDC_AUDIT_AND_PROOFS.md). RCC holds; Theorem 2 needed one assumption made explicit. AP-RDC was safe in 24 of 24 conditions (worst 2.7%) but closed only 1.16 times as many alerts as RCC (target 1.25, not met) and as many as the simple all-links rule. On real alerts it closed nothing with models from other environments. RCC stays the core of the paper.

> **Third update, 22 December 2026.** Literature review (NOVELTY_REPORT.md), corrected estimator, RCC without recalibration, RCC+ and two new baselines. Experiment 9, on new seeds: RCC safe in 24 of 24 conditions (worst 2.7%), counts up to 6.9%, linkage averaging up to 5.9%. "All possible links" is also safe in simulation and closes more alerts. Experiment 10: evidence masking did not defeat it. On real alerts RCC now closes almost nothing (at most 0.5%); the unsafe closures on DEDALE reported below belonged to the recalibrated version. The updates below describe earlier versions.

> **Second update, 22 December 2026.** The paper now centres on robust component closure (RCC). Experiment 5: attack share among closed alerts at most 3.6% for RCC in 24 conditions (upper limit above 4% in one, so the strict declared criterion was missed), against 7.7% for counts. One vote per component is a close competitor. Experiment 7, on real alerts: repeats without new evidence made 1.0% of investigations newly closable under counts and 0.03% under RCC, but models transferred poorly between environments and RCC was unsafe on DEDALE (19.5% attacks among closures).

> **Update, 22 December 2026.** Experiment 3 tested the hypothesis raised at the end of section 6 and was **supported** under a rule fixed in advance. When investigations are more redundant than those used for calibration, count-based false dismissals rise from 1.4% to 6.3% (rho 0.5) and from 1.7% to 9.1% (rho 0.75). The component likelihood holds them to 2.3% and 3.0%. Component *features* (M2) do not protect safety. The manuscript is built on this result. See results/metrics/exp3_contrasts.csv.

Evidence level: **synthetic simulation only**. Nothing here is evidence about a real SOC.
Code status: **independent clean-room implementation**. The existing Phase 2 ZIP was not supplied, so its results have not been reproduced.

## 1. Verdicts under the rules fixed before the runs

| Claim | Verdict | Why |
|---|---|---|
| C1: component features improve risk estimates | **GO (synthetic level)** | Closes 54% (rho 0.5) and 56% (rho 0.75) of the counts-to-oracle Brier gap; the bar was 25% |
| C3: DVI cuts investigation cost at matched safety | **NO-GO** | 0 of 4 budgets reach a 10% saving over the best non-DVI scheduler |
| C1 to C3 link: better risk estimates make safer triage | **Only under strong dependence** | At rho 0.5, component DVI is not detectably safer than blind DVI at matched escalation load. At rho 0.75 it is, in 2 of 12 comparisons |

The paper as proposed (component provenance *and* DVI, both beneficial) is not supported. A narrower paper is.

## 2. Experiment 1: does component structure help?

Change in held-out Brier score against counts only (M0). 30 replicates of 800 test alerts; negative is better; Holm-adjusted across the 18 primary contrasts.

| rho | M1 aggregate: gap closed | M2 components: change (95% CI) | Relative | p (Holm) | M2 gap closed | M4 gap closed |
|---:|---:|---|---:|---:|---:|---:|
| 0 | none (worse) | +0.0003 (+0.0001, +0.0005) | +0.5% | 0.018 | none (worse) | tiny gap |
| 0.066 | none (worse) | +0.0002 (-0.0000, +0.0004) | +0.3% | 0.12 | none | tiny gap |
| 0.25 | 10% | -0.0015 (-0.0021, -0.0008) | -1.8% | 0.004 | 36% | 72% |
| 0.50 | 9% | -0.0046 (-0.0053, -0.0039) | -4.7% | <0.001 | 54% | 84% |
| 0.75 | 7% | -0.0072 (-0.0083, -0.0060) | -6.6% | <0.001 | 56% | 79% |
| 1.00 | 7% | -0.0091 (-0.0104, -0.0079) | -7.9% | <0.001 | 55% | 77% |

1. **Aggregate features are the wrong summary.** They close at most 10% of the gap at any dependence level.
2. **M3 never detectably beats M2** under either generator. Drop the aggregate features.
3. **The four features (n_B, n_M, m_B, m_M) lose information**, as Corollary 3 predicted. The component likelihood (M4) uses the full composition and beats M2 at every rho >= 0.25, including under the copula generator it was not designed for (57-79% of the gap closed there).
4. **There is a small real cost at rho = 0.** It is within the declared tolerance but statistically detectable.
5. **The benefit needs uneven component sizes.** When every activity has exactly two observations, M2 gains nothing (-0.0001, p = 0.60).
6. **The result is not an artefact of a linear learner.** Gradient boosting closes 42% (rho 0.5) and 48% (rho 0.75) with M2.

### Why the pilot found nothing
At the pilot's correlation of 0.066, even the oracle is only 0.4% better than counts, so no feature could have shown a gain. At 0.25 the aggregate features close 10%. A null result was the expected outcome of that design. One pilot number needs checking in the audit: at dependence 1 the *different-group* correlation is 0.0292, 44% of the same-group value and higher than at dependence 2 (0.0093). In a correct simulator it should be near zero.

### Edge rules (rho = 0.5)
| Rule | Component F1 | M2 gap closed | M4 gap closed |
|---|---:|---:|---:|
| True grouping (reference) | 1.00 | 61% | 95% |
| Id first, IoU 0.25 (primary) | 0.91 | 54% | 84% |
| Id first, IoU 0.01 to 0.50 | 0.89-0.90 | 48-54% | 80-83% |
| Entity + time only | 0.87 | 49% | 76% |
| Id first, IoU 0.75 | 0.69 | 43% | 60% |
| Same host | 0.73 | 23% | 49% |
| Event id only | 0.30 | 24% | 29% |
| Same source | 0.21 | none | none |

The result is stable for any reasonable overlap threshold and disappears for the indiscriminate rule. This answers the "heuristic aggregation" objection on synthetic data. The entity-and-time rule matches how the simulator lays out metadata, so real telemetry will recover components less well.

## 3. Experiment 2: do schedulers differ at matched safety?

20 paired replicates of 2,000 test alerts, rho = 0.5. Component DVI against each alternative that uses the same risk model, at a matched 5% false dismissal rate:

| Budget | vs most-informative-first | vs fixed order | vs cheapest-first | vs oracle |
|---:|---:|---:|---:|---:|
| 5 | -0.9% | -0.9% | **+11.5%*** | +0.2% |
| 7.5 | -1.8%* | -0.9% | -0.7% | +0.2% |
| 10 | -2.6%* | -2.2% | +0.3% | +0.6% |
| 13 | -2.5%* | -3.3%* | +2.2% | +1.0% |

\* Holm-adjusted p < 0.05.

1. **Savings are 1-3%, not 10%.** At rho = 0.75 the largest saving over most-informative-first is 4.2%.
2. **There is no headroom.** The oracle, with perfect provenance and parameters, costs within about 1% of component DVI. Improving the provenance model or tuning DVI cannot rescue a large cost claim in this setting.
3. **DVI is mostly not DVI.** On 54-61% of its post-anchor steps no single query could change the decision, so every DVI is exactly zero and the entropy fallback chooses. That fallback is HESP's published rule.
4. **Dependence-aware selection has a small effect.** It costs 1.2-2.2% less than blind selection with the same risk model at budgets 7.5, 10 and 13; only budget 13 survives Holm correction.

### The trap you warned about is real
At the frozen thresholds and budget 10, component DVI looks better on cost and workload, but it dismisses more attacks:

| Scheduler | Cost | Escalation load | False dismissal rate |
|---|---:|---:|---:|
| Component DVI | 7.21 | 75.2% | **2.57%** |
| Most informative first | 7.54 | 78.7% | 1.87% |
| Fixed order | 7.50 | 79.9% | 1.97% |
| Cheapest first | 7.32 | 83.4% | 1.40% |
| Blind DVI, blind risk | 7.78 | 79.9% | 1.92% |

McNemar's exact test finds more false dismissals than every non-oracle alternative at every budget (all Holm p < 0.03). That test treats alerts in one campaign as independent, so read it as supporting evidence only.

### Does better risk estimation make triage safer?
Component DVI against blind DVI, false dismissal rate at matched escalation load (0.5, 0.6 and 0.7, four budgets):

- **rho = 0.5:** no detectable improvement in any of 12 comparisons, and one detectable *worsening* (load 0.5, budget 13: +6%, Holm p = 0.008).
- **rho = 0.75:** 11% and 16% lower at load 0.7 with budgets 7.5 and 13 (Holm p = 0.042 and 0.044); the other 10 are not detectable.

So a 7% better Brier score at moderate dependence does not buy safer decisions once Platt scaling and matched workload are applied. The gain appears only when dependence is strong.

### A weakness in my own endpoint
"Cost at matched FDR" ignores analyst workload. Cheapest-first ties or wins on it, but at the same 5% false dismissal rate it escalates 3.5-5.2 points more alerts than component DVI (Holm p = 0.002 at each budget). The verdict stands as declared. For the next study, match on FDR **and** escalation load. On that basis cheapest-first is clearly worse, but most-informative-first is still statistically level with DVI on both safety and escalation at rho = 0.5.

### Gates
Gate violations: 0 in 6.72 million scheduler decisions. This holds **by construction** and must not be reported as a finding. Without the gates, empty-only dismissals would have been at most 0.3 per 2,000 alerts, because a calibrated Bayesian model already treats EMPTY correctly. Empty-search dismissal is a failure of LLM reasoning, so this simulator cannot test the gate's value. Alert-Bench can.

## 4. Corrections to the proposal

1. **tau_E = 0.60 is not derived from the cost model.** tau_D = 0.04 implies a 24:1 loss ratio, under which the Bayes rule escalates everything above 0.04 once querying stops. Present 0.60 as an early-stopping boundary.
2. **The predictive identity needs conditions.** It fails after Platt scaling, for a discriminative model with a separately fitted outcome model, and when a returned event id changes the graph. The last case is specific to provenance modelling and seems worth a short formal treatment.
3. **Rename FDR.** Reviewers read it as false *discovery* rate, and the paper also uses Holm correction. Use "false dismissal rate (FDmR)".
4. **Null results need a ceiling.** Report the oracle gap next to every null result, so a reader can tell "no effect" from "nothing to find".

## 5. Novelty: what is already taken

| Work | What it already does | What it leaves open |
|---|---|---|
| [Zhou et al. 2026, EMNLP](https://doi.org/10.18653/2026.emnlp-main.509) | Connected components of a page-similarity graph **define effective sources**, used to filter retrieved pages | No posterior, no decision loss, no security setting |
| [Bara 2026](https://doi.org/10.48550/arXiv.2609.01873) | Bayesian provenance-aware aggregation; shows report count cannot identify evidence | No security setting, no query scheduling |
| [Liu and Wang 2026 (HESP)](https://doi.org/10.48550/arXiv.2609.33446) | Information gain per cost for LLM alert-triage probes, with a posterior stopping rule | Does not model correlated probes; no asymmetric loss in selection |
| [Tsegai et al. 2026 (AIDA, Alert-Bench)](https://doi.org/10.48550/arXiv.2610.10608) | Typed success/empty/failed ledger; dismissal needs affirmative benign evidence; documents empty-result dismissal | No calibration or dependence model |
| [Park et al. 2026 (SEF-DG)](https://doi.org/10.48550/arXiv.2612.01660) | Budgeted triage that discounts alerts from an already-covered incident | Dependence between alerts, not within one investigation |
| [Valeur et al. 2004](https://doi.org/10.1109/tdsc.2004.21) (not read in full) | Classical alert correlation and fusion | |

So these can no longer be claimed as new: connected components as independent sources; EMPTY differing from benign; value-per-cost query selection for alert triage. The searches were targeted, not systematic, so a full review could find closer work.

**What still looks defensible:** a component-likelihood risk model for one investigation's telemetry; the result on when component features can and cannot help; the graph-revision condition on the predictive identity; and the matched-safety evaluation showing how little of the calibration gain reaches the triage decision.

Coverage: the papers I read came to me as an automatic summary of their full text, and the summaries of HESP and AIDA covered most but not all of the page. Check exact statements in the originals before citing them. arXiv identifiers resolve, but retraction status was not checked for them.

## 6. Recommendation

**Do not write the manuscript around DVI scheduling.** Reframe it as: *when does provenance structure change what an investigation is entitled to conclude, and when does it not?* Make M4 the method, M2 the ablation, and report the scheduler result as a negative finding.

Before any manuscript:
1. Audit the real Phase 2 code and check the 0.0292 correlation.
2. **Measure rho and component sizes in Alert-Bench telemetry.** This is the cheapest decisive test. If same-activity correlation is well below 0.25, or components are uniformly small, the C1 benefit will not appear on real data and the project should pivot. A triage benefit probably needs correlation nearer 0.75.
3. Test M4 when calibration data are scarce or dependence shifts between sites. Platt scaling repaired much of the blind model here (its fitted slope was 0.73 at rho = 0.5, against 0.94 for the component model). Whether provenance helps most when that repair is unavailable is an untested hypothesis.
