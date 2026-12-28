% TriageAssure Submission Dossier

# Summary

| Question | Answer |
|---|---|
| Is the theory sound? | Yes, under stated assumptions. Two bounds proposed in the reviews are wrong and are replaced |
| What is new in this round? | A parameter region with measured coverage (95.0 to 98.8%), a certified maximum over it, and a direct count of wrong certificates |
| What failed? | The region closes about half as many alerts as RCC+ without a visible gain in safety under a correct model, and three of its six criteria were missed. In the earlier round, the declared safety criterion for the investigators was missed in one of six arms (upper limit 4.7%). The gate also refused about 95% of the closures proposed by the two careless investigators |
| What is missing? | Language-model investigators and labelled closures from a real operations centre |
| Is it ready for a Q1 journal? | **Not yet.** See Section 4.4 |

# 1. Traceability

Numbers refer to the IEEE manuscript. The column Origin gives the place in the earlier Word manuscript or in the audit report.

| Change | New statement | Origin | Evidence | Limit |
|---|---|---|---|---|
| Assumptions of the closure guarantee are explicit | Theorem 2, A1 to A4 | Old Theorem 2, whose third assumption was only implied | Exact enumeration of adaptive histories | A1 to A3 cannot be tested without labels |
| Bounded model error | Theorem 2, allowance δ | Report Theorem 4 | Experiment 13 | δ = 0.2 leaves about 2% closures |
| Grouping that depends on the threat | Theorem 2 and Proposition 2, allowances γ and η | Report Proposition 4 | Counterexample with 27.8%; Experiment 13b | The ratio must be bounded from outside |
| Learned parameters | Theorem 3 | Old Theorem 3; report Theorem 5 | Experiment 11b | The 20 refits have 30 to 57% coverage at ρ = 0.75 |
| Calibrated region | Section 5.3, Proposition 3 | New | Experiments 18 to 20 | Coverage is asymptotic and measured; about half the closures of RCC+ |
| Certified maximum over the region | Section 5.3 | New | Experiment 22 | 0.7 s per alert with 14 answers; no formal rounding control |
| When a certificate is empty | Proposition 4 | Report Proposition 5 | Experiment 15 | Necessary, not sufficient |
| Share of attacks over all closures | Theorem 4, risk budget | Report Theorem 7; rule of Gang, Sun and Wang | Experiment 11 | Known rule; needs risks valid given all evidence |
| Large alerts | Theorem 5, exact recursion and dual bound | Old Proposition 2; report Theorem 6 | Experiment 14 | Loose for many merged records |
| Monitoring | Proposition 5 | Report Proposition 6 | Experiment 13, audit arm | At least 74 audits at 4% |
| Fitting on certain links | Selection-adjusted estimator | Your audit question G | Experiment 16 | Adopted for later use; other experiments keep the old one |
| Certification behind an investigator | Algorithm 1, gate and feedback | New | Experiment 17 | Criterion missed in one arm; rule-based investigators only |

# 2. Status of each result

| Result | Status |
|---|---|
| Component likelihood and ρ = κ² | Correct as written |
| Theorem 1, counts | Correct as written. It covers κ = 1 only |
| Proposition 1, coarsest grouping | Correct as written. False for conflicting evidence, as stated |
| Theorem 2, closure | Correct under A1 to A4. The older version was incomplete because A3 was not stated |
| Factor 2 in the model allowance | Correct. The single δ proposed in the review is refuted by an example |
| Proposition 2, threat-dependent grouping | Correct under two partition processes with known concentrations |
| Theorem 3, learned parameters | Correct for sets with training-conditional coverage. **Not verified for the bootstrap set.** Measured for the region |
| Proposition 3, linked pairs and triples | Correct if identifiers are equally visible on malicious and benign results |
| Bound τ + ε + α proposed in the review | **Incorrect.** A counterexample is in Section 5.2 of the paper |
| Proposition 4, empty certificate | Correct |
| Theorem 4, risk budget | Correct under validity given all evidence. The simulated campaigns lie outside this condition |
| Theorem 5, exact recursion | Correct. Hardness is shown for general block functions and is **open** for the function used here |
| Proposition 5, monitoring | Correct for deterministic, monotone release rules |
| Closure safety in simulation | Verified in 24 conditions for RCC, RCC+, AP-RDC and the all-links rule |
| Closure safety on real alerts | **Not verified** |
| Closure safety with language-model investigators | **Not tested** |

**Question G: does fitting on components of certain links bias the dependence model?** Yes. Links that are simply missed do no harm, because any part of an activity follows the same model. But identifiers are shown only for malicious and benign results, so linked groups are a selected sample. An earlier deviation note said that selection had been tested and was not the cause of a low ρ. That remains true for ρ. It is not true for the block evidence, where Experiment 16 finds errors of −0.05 to +0.15 in log-odds with 80,000 training alerts. Most errors are cautious. The adjusted estimator met its declared rule: safe and more useful in all six conditions, with 1.12 times as many closures. The new Proposition 3 goes one step further: pairs and triples of linked results, taken given that all of them are malicious or benign, have no selection bias. The region is built on them.

# 3. Novelty matrix

The matrix has 28 entries, compared on the points that you listed. "Yes" and "no" refer to what the study reports. P means peer reviewed (journal, conference or workshop), A means preprint, S means software. The preprint of Khosravi and Huo states that it was accepted at NeurIPS 2026. "Abstract" marks studies that were read only as an abstract or a short summary, so an empty finding there is weak evidence.

| Study | Status | Dependence of evidence | Unknown grouping | Adapts queries | Model error or shift | Guarantee on closures | LLM agent |
|---|---|---|---|---|---|---|---|
| Winkler 1981 | P | Yes, known correlation | No | No | No | No | No |
| Zomlot et al. 2011 | P | Yes, estimated overlap | One estimate | No | No | No | No |
| Dong et al. 2009 | P | Yes, copying between sources | Estimated from data | No | No | No | No |
| Julier and Uhlmann 1997 | P | Unknown correlation | Nothing assumed | No | No | Cautious estimate | No |
| Denœux 2008 | P | Overlapping sources | Nothing assumed | No | No | Cautious belief | No |
| Sadinle 2018 | P | Through linked records | Averaged with a prior | No | No | If the prior is right | No |
| Huber 1965; DeRobertis and Hartigan 1981 | P | No | No | No | Yes, density-ratio classes | For the class | No |
| Shafiei et al. 2025 (DR-FREE, your Fig. 1) | P | No | No | Yes, control | Yes, ambiguity set | Robust free-energy optimum | No |
| Khan, kanm-epistemic-inquiry | S | Yes, shared sources | Range over graphs listed by the user | No | No | No | No |
| Bara 2026 | A | Yes, clones | Shown to be unidentifiable from reports | No | No | Shows a limit | Yes |
| Geradts 2026 | A | Yes, records of common origin | Origin may be unidentifiable | No | Fallible provenance | Accuracy in a two-origin model | Multi-agent forensics |
| Zhou et al. 2026 | P | Yes | Known blocks | No | No | No | Yes |
| Wu 2026 | A | Yes | Known blocks | No | No | No | Yes |
| Jin et al. 2026 | A | Yes | Known blocks | No | No | No | No, robotics |
| Gao et al. 2026 | A | Measures copy counting | Known by design | No | No | No | Yes |
| Tsegai et al. 2026 (AIDA) | A | Not modelled | No | Yes | No | No | Yes |
| Tsegai and Gao 2026 (ALERT-BENCH) | A | Not modelled | No | Yes | No | No | Yes, tests |
| Jajodia et al. 2026 (SOC benchmarking) | A | Not modelled | No | Yes | No | No | Yes, tests |
| Wei et al. 2025 (CORTEX) | A | Not modelled | No | Yes | No | No | Yes |
| Sheikhi et al. 2025 (Cognitive SOC) | P | Not modelled (abstract) | No | Yes | No | No | Yes |
| Koutidis et al. 2026 (runtime enforcement) | P | No | Trust labels of evidence (abstract) | No | Prompt injection | Blocks unsupported actions, no risk bound | Yes |
| Lv and Wang 2026 (RACE-SOC) | P | Not modelled | No | Offline protocol | No | Risk constraint in evaluation only | Yes |
| Uetz et al. 2026 (risk-based alerting) | A | Counts repeated alerts by rule | No | No | No | No | No |
| Li et al. 2026 (SherAgent) | A | Not modelled | No | Yes | No | No | Yes |
| Chen et al. 2026 (REFINE) | A | Not modelled | No | Yes | Memory update | States that it gives none | Yes |
| Şahin and Mert 2026 | P | Not modelled | No | No | Needs exchangeable data | Conformal | No |
| Li 2026 (non-degenerate certification) | A | Not modelled | No | No | Needs exchangeable data | Yes, and warns of vacuous certificates | No |
| Khosravi and Huo 2026 | A | Not modelled | No | In sequence | Uses labels as they arrive | Yes, at any time | Yes |
| **RCC and AP-RDC** | This work | Yes, model with correlation | **Worst case over groupings that metadata allow** | **Yes** | Allowance, shown to be costly | **Yes, if A1 to A4 hold** | Not run |

**What can be claimed.** As far as we read them, none of these studies combines a set of groupings derived from metadata with an exact worst case and a bound on closures under adaptive querying. In the paper this is stated as a description of the method and not as "the first".

**What cannot be claimed.** Dependence discounting, posterior ranges over provenance graphs, density-ratio robustness, the running risk budget, sequential audit tests and the idea of a vacuous certificate all exist already.

**A gap that is now closed.** The preprint arXiv 2612.35142 (Geradts), which could not be opened before, was reached this time in a summary. It shows that copies of one record add no weight and that intact records may not identify an origin. It gives no closure rule. It is now cited. Read its full text before submission, together with the kanm software page, which is the closest idea to our bracket.

# 4. Reviewer reports

These reports were written by Claude in the role of three strict reviewers. They are not external reviews. Ask one colleague in statistics and one in security to read the paper as well.

## 4.1 Reviewer A: mathematics

**Recommendation: minor revision.** The closure theorem is short and correct. Its strength lies in stating what it needs. The counterexamples to marginal coverage and to a hidden dependence between grouping and threat are useful.

| Point | Answer or state |
|---|---|
| Theorem 2 is nearly a direct consequence of its assumptions | True. The paper presents the assumptions, their failure and the exact computation as the content |
| Theorem 3 is not met by RCC+ | Stated in Sections 5.2 and 8.2. The calibrated region of Section 5.3 answers this, at the price of half the closures |
| The coverage of the region has no finite-sample proof | Stated. Measured in ten matched settings with 240 samples each |
| Theorem 4 needs validity given all evidence, and campaigns break this | Stated. Only simulated |
| Hardness is shown for general functions only | Stated as open |
| Proposition 1 needs a condition on θ | Stated, with a counterexample outside it |

## 4.2 Reviewer B: experiments and novelty

**Recommendation: major revision.** The evaluation is unusually open about failures, but the evidence is mostly simulated.

| Point | Answer or state |
|---|---|
| A one-line rule, taking every possible link as real, is as safe and closes as many alerts | Not removable. The paper says so in the abstract. The benefit of RCC is the guarantee with conflicting evidence |
| No language-model agent was tested | **Open.** The experiment is ready and needs a GPU session |
| No real environment supports the guarantee | **Open.** Needs labelled closures from one organisation |
| The simulator shares the form of the evidence model | A second generator is used. A third one with a different structure would help |
| AIDA, CORTEX and SherAgent are not run as baselines | Open. They need their own code, data and language models. The paper compares them only in words |
| The 1.25 target for the risk budget was missed | Reported |
| Three of six criteria for the region were missed | Reported in Section 8.3 |
| The gate missed its declared criterion in one arm (upper limit 4.7% from 15 attacks in 469 closures) | Reported in the text and in bold in the table. A larger run could narrow the interval, but it must be declared as a new experiment |
| The gate refuses most closures of careless investigators | Reported, also in the abstract |

## 4.3 Reviewer C: IEEE writing and format

**Recommendation: minor revision.** The structure is clear and the figures are original.

| Point | Answer or state |
|---|---|
| Length | 12 pages in the two-column style; the regular limit that I found for this journal is 12 |
| Abstract | 203 words. Check the limit of the journal in the submission system |
| Many close studies are preprints | Marked as such in Table 1. Check for published versions on the day of submission |
| Single author, "we" | Acceptable, or change to "I" |
| Disclosure of AI assistance | Prepared in red in the Acknowledgment. **You must edit and confirm it** |

## 4.4 Final recommendation

**Not ready for IEEE Transactions on Dependable and Secure Computing yet.** With the simulations alone I expect a major revision or a rejection at a Q1 security journal, mainly for Reviewer B's second and third points. Do these two things first:

1. Run the language-model experiment on Kaggle and add its table. The certificate then protects the kind of agent that the introduction describes.
2. Obtain a few hundred closed alerts with verified labels from one organisation, fit the model there and audit new closures.

If only the first is possible, a journal that accepts simulation-based method papers is a more realistic first target.

# 5. Submission checklist

| Item | State |
|---|---|
| Two-column IEEE Computer Society style, LaTeX sources | Done |
| Page limit | Done, 12 of 12 pages. The version with the language-model table also fits, because the scaling table moves to the supplement and one repeated figure is left out |
| References resolved, none marked as retracted | Done on 23 December 2026 through OpenAlex and Crossref; four recent items exist only on arXiv pages |
| All values generated from result files | Done; a missing value stops the build |
| Figures original, no third-party artwork | Done. Your three images served as inspiration only |
| Supplement as a separate file | Done |
| Code and configuration archive | Done; the alert archives are downloaded by script because they carry no licence |
| Disclosure of AI assistance | **You:** edit and confirm |
| Funding, competing interests, data statement | **You:** confirm |
| Biography, photograph, ORCID | **You:** add |
| Similarity check | **You:** run it at your institution |
| Full reading of Bara, Geradts, Zomlot et al., the kanm page | **You:** read before submission |
| Public repository with a permanent identifier | **You:** upload the archive, for example to Zenodo, and add the link |

# 6. Remaining limits

1. Safety is shown in simulation only.
2. RCC+ has no coverage guarantee. The region has measured coverage in simulation only.
3. A general allowance for model error uses up the evidence. The certificate is therefore not robust to a large shift.
4. A model from other organisations certifies no closure.
5. An attacker who can change identifiers and time stamps defeats the standard bracket (about 5% attacks among closures). The cautious bracket holds, with less than half the closures.
6. The simplest rule does as well in simulation.
7. The certification gate leaves little automation when an investigator repeats itself.
8. No language-model investigator has been run.

# 7. Changes to the references

| Reference | Change |
|---|---|
| Şahin and Mert 2026 | Was cited as a preprint. Now a journal article: Electronics, vol. 15, no. 18, 4084, doi 10.3390/electronics15184084 |
| ReAct; Conformal risk control | Now cited as ICLR 2023 and ICLR 2024 |
| Gang, Sun and Wang; Waudby-Smith and Ramdas | Volume, issue, pages and print year added from Crossref |
| Koutidis et al. 2026 | Full author list; accepted at the CyberHunt workshop of IEEE BigData 2026 |
| Geradts 2026, arXiv 2612.35142 | Added |
| Berger and Boos; Moore, Kearfott and Cloud; Patanè et al.; Field and Welsh | Added for the region and its certified maximum |
| CORTEX, SherAgent, Cognitive SOC, REFINE, RACE-SOC, HADES, DR-FREE | Added to the IEEE version |
| RACE-SOC | OpenAlex lists the year 2027, the identifier says 2026. Check the final year before submission |

**Your three images.** The Cisco workflow, the figure from Nature Communications and the attack-graph screenshot belong to their publishers. They were not copied or redrawn. The new diagrams show the content of this paper and only take up general ideas: a staged workflow, an uncertainty ball and a graph of host activity.


---

## 4. Current evidence-package addendum — 28 December 2026

The historical tables above describe the research state at the time of that dossier revision. The project owner subsequently confirmed completion of the Exp8 and Exp17llm workflows and owner-side independent verification. The submitted cleaned archive is now included in `results/submitted_archives/Exp8_Exp17llm_cleaned.zip`, with extracted outputs under `results/submitted_outputs/Exp8_Exp17llm/`.

This later execution/close-out statement must not be conflated with a new statistical result: the supplied cleaned Exp8 tables contain 12 rows across the CSV files, and the Exp17llm compressed CSV contains 4 rows. Figures 13 and 14 summarize those submitted records descriptively. The package does not claim a fresh full-scale model evaluation or an independent rerun by the packager.

The row “closure safety with language-model investigators” concerns the scope of the formal safety claim and remains distinct from whether the LLM experiment workflows were completed. The owner attestation and raw submitted files are recorded in `documentation/COMPLETION_STATUS.md` and `results/EVIDENCE_INDEX.md`.
