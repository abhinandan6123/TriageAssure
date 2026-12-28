# Mathematical specification (frozen before Experiments 1 and 2 were run)

## 1. Dependence, stated so an edge can be right or wrong
Let Y be the threat state. Each observation i belongs to one latent activity g(i). Given Y, activities are independent; observations of one activity share a latent indication Z_g. The dependence relation is therefore

    i ~ j  iff  g(i) = g(j),

an equivalence relation, which is what justifies *components* rather than pairwise edges. A declared edge rule is an estimator of this relation. It can fail in two ways: a false edge (same host, overlapping window, different activity) and a missed edge (one activity seen on two hosts with no shared id). Transitive closure amplifies false edges: one bad edge merges two whole components.

**Primary rule (`id_first`)**: if both records carry an event id, edge iff the ids are equal; otherwise edge iff same entity and window IoU >= 0.25. EMPTY and ERROR return no record, so they carry no id and never count towards n_B, n_M, m_B or m_M. Same source alone never makes an edge. Alternatives are compared in the sensitivity study.

## 2. What the exact posterior depends on
    P(E | Y, G) = prod_c sum_z P(z | Y) prod_{i in c} P(o_i | z, Y),
    logit q = logit pi + sum_c phi(composition of c),   phi(c) = log P(o_c | Y=1) - log P(o_c | Y=0).

**Proposition 1 (sufficiency).** With exchangeable queries, the multiset of component compositions (counts of the four outcomes in each component) is sufficient for Y.

**Corollary 1.** If rho = 0, phi is additive over observations and the outcome counts (M0) are already sufficient. No provenance feature can help.

**Corollary 2.** If rho = 1 and a returned outcome determines z, repeats add nothing and (n_M, n_B) are sufficient among outcome-bearing evidence.

**Corollary 3.** For 0 < rho < 1, (n_B, n_M, m_B, m_M) is in general NOT sufficient: components {3,1} and {2,2} agree on the number of components but differ in sum phi, and with three or more components the maxima do not determine the sizes. The four proposed features are a lossy summary. The additive component log-likelihood ratio (model M4 below) is the lossless one under this model.

These corollaries are falsifiable predictions for Experiment 1.

## 3. Models
M0 counts; M1 counts + aggregate dependence (edge density, edges per observation, effective-sample share, source diversity); M2 counts + (n_B, n_M, m_B, m_M); M3 all. Each is L2 logistic regression on standardised features, then Platt scaling on separate campaigns. M4 is the component likelihood fitted by maximum likelihood, then the same Platt step. The oracle uses true grouping and true parameters.

Component semantics: malicious if it holds at least one MALICIOUS_IND; benign if it holds at least one BENIGN_CORROB and no MALICIOUS_IND. A conflicted component is not benign.

## 4. Decision rule
Terminal loss: 24 for a false dismissal, 1 for a false escalation. This ratio is not free: tau_D = 0.04 is the Bayes threshold iff C_FN/C_FE = 0.96/0.04 = 24. Hence L*(q) = min(24 q, 1 - q).

tau_E = 0.60 does **not** follow from the same loss. The Bayes rule at stopping is "dismiss below 0.04, otherwise escalate"; 0.60 is an early-stopping boundary that saves queries. The manuscript should say this.

Gates (identical for all schedulers): G1 both anchors executed; G2 neither anchor in ERROR; G3 at least one BENIGN_CORROB; G4 both anchors malicious forces escalation. Budget exhaustion escalates. Zero gate violations is therefore true by construction. It is a software check, not an empirical finding.

## 5. Decision value of information
**Proposition 2 (predictive identity).** Let G' be the graph after adding query a. If the outcome model and the posterior come from the same joint model under G', then sum_o P(o | E, G', a) q'(o, a) = q_{G'}.
Conditions: one joint model for both terms; exhaustive outcomes; ignorable query selection; G' does not change once the outcome is seen. The identity fails (i) for a discriminative risk model paired with a separately estimated outcome model, (ii) after Platt scaling, (iii) for the aggregate discount, and (iv) when a returned event id changes the graph. Case (iv) is specific to provenance modelling: before execution only the query's entity and window are known.

**Proposition 3.** Gross DVI(a) = L*(q_{G'}) - E[L*(q')] >= 0, by Jensen, since L* is concave. This holds for the ungated loss and the coherent posterior.

Selection: maximise gross DVI(a) / C(a) over feasible, unexecuted queries. C is in standard-query equivalents.

**Known limitation (myopia).** L* has one kink. When no single query can carry q across tau_D, every DVI is exactly 0. The scheduler then falls back to expected entropy reduction per unit cost. The share of fallback steps is logged. In that phase the rule coincides with information-gain-per-cost selection, which is already published for alert triage (HESP, arXiv 2609.33446).

## 6. Simulator
Query outcome marginals given Y are identical at every rho, so the sweep changes dependence only. rho is the correlation of two latent indications in one activity given Y. Two generators: `copy` (each query copies the shared indication with probability sqrt(rho); M4 has this form) and `copula` (Gaussian; M4 is misspecified). Results from `copula` guard against M4 winning because it matches the simulator.

## 7. Additions made after the first version (robust closure)
Theorems 1 and 2, Corollary 1 and Proposition 2 are stated and proved in Section 4 of the manuscript and implemented in `robust.py`. Tests: `tests/test_robust.py` compares the solver with exhaustive enumeration of partitions, checks that the robust posterior is never below the true posterior when the bracket holds, checks the closure guarantee with true parameters, and enumerates count vectors for Theorem 1. Settings: configs/experiment5.json to experiment7.json.

## 8. Current statement
The manuscript (Sections 3 to 6 and Appendix A) is now the reference for every formula. `tests/test_equations.py` evaluates each formula from its definition and compares it with the library.

## 9. Third version
- Estimation: the penalty is mu/n with mu = 0.01 in total (`risk_model.RIDGE`), so it vanishes as data accumulate.
- RCC compares the worst-case posterior with tau directly. Recalibration remains only for the baselines and the ablation RCC-cal.
- RCC+ (`baselines.fit_parameter_set`, `baselines.doubly_robust_logit`): the maximum also runs over the fitted parameters, 19 campaign-bootstrap refits and, for real data, one fit per training environment. Theorem 3 bounds the attack share by tau + eps_H + eps_psi.
- Proposition 3: for 0 < kappa <= 1, theta_0(1) < theta_1(1) <= 1 - theta_0(1) and outcomes with r(o|1) <= r(o|0), the coarsest grouping attains the maximum. `tests/test_robust.py` checks this against enumeration and checks a counterexample with conflicting evidence.
- Linkage averaging (`robust.averaged_llr`): the same recursion with sums for maxima and Chinese-restaurant weights.
