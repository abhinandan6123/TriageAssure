% TriageAssure Novelty Report

# 1. Verdict

The central method appears to be new. Several ideas around it are not, and the earlier manuscript claimed too much for one of them. The new manuscript states both lists in Section 2.8.

| Claim in the paper | Verdict | Reason |
|---|---|---|
| Close only if the risk is low under the worst grouping between certain and possible provenance links, computed exactly | Appears new | No study found maximises over the groupings that partial metadata allow, or uses such a maximum to stop an investigation |
| Bound on attacks among closed alerts for adaptive investigators when the grouping and the parameters are uncertain (Theorems 2 and 3) | Appears new in this form | The step that a correct posterior survives optional stopping is known and is now credited |
| When "take every possible link as real" is exactly the worst case (Proposition 3) | Appears new | The rule itself follows the known cautious approach; the condition was not found |
| Counts cannot be both useful and safe (Theorem 1) | Partly known | Bara (2026) proved the related result for two binary reports. Ours extends it to closure decisions, any counts and any outcome channel. It is no longer presented as the first such result |
| Closure safety when investigations become more redundant, including real alerts | Appears new | No study of this shift was found for alert triage |
| Connected components as independent sources | Not new | Used by Zhou et al. (2026) and others |
| Discounting dependent evidence | Not new | Winkler (1981), Dong et al. (2009), Zomlot et al. (2011), Wu (2026) |
| Error guarantees for automatic alert closure | Not new | Şahin and Mert (2026) and Li (2026), but only for exchangeable data |

"Appears new" means that the search described below did not find it. No search can prove that something does not exist.

# 2. How the search was done

Web searches in December 2026 covered eleven themes: dependent alerts in intrusion detection; copying and source dependence in data integration; data incest and correlation neglect; conservative fusion under unknown correlation; robust forecast aggregation; uncertainty of record linkage; optional stopping; conformal guarantees for triage; redundant evidence in language-model agents; provenance-aware aggregation; and sequential testing. Digital object identifiers of the newly cited published works were checked against Crossref. All resolved to the intended work, and none was marked as retracted.

**Reading depth.** The closest study (Bara 2026) was read as a detailed account of its full text. Most others were read as automatic summaries or abstracts. One item could not be opened: the page of the software *kanm-epistemic-inquiry*, which reports the range of posteriors over candidate provenance graphs. Only its search extract was seen. It is the closest idea to our bracket, so please read it before submission.

# 3. The works that come closest

| Work | What it does | What remains different here |
|---|---|---|
| Bara 2026, arXiv 2609.01873 | Shows that reports alone cannot separate clones from confirmation | No rule for closing under uncertain grouping, and no error bound |
| kanm-epistemic-inquiry (software) | Reports the posterior range over graphs that the user lists | Ours derives the class from metadata, solves it exactly and bounds closure errors |
| Zomlot et al. 2011, AISec | Combines dependent alerts with estimated overlap | One estimate, no worst case and no closure rule |
| Sadinle 2018, Annals of Applied Statistics | Averages over uncertain record links | Needs a prior on redundancy; now a baseline |
| Denœux 2008, Artificial Intelligence | Cautious combination of overlapping sources | Does not use partial metadata; its spirit is now a baseline |
| Şahin and Mert 2026, Electronics | Conformal zones for automatic closure | Requires exchangeable data |
| Jin et al. 2026, arXiv 2609.01662 | Counts one unit per supplied provenance block | Takes the blocks as known |
| Gao et al. 2026, arXiv 2610.06192 | Measures how language models count copies | A measurement study; relevant to our language-model experiment |

# 4. What the review changed in the work

1. **Theorem 1** is reframed and credits Bara.
2. **Two baselines were added:** linkage averaging, and taking every possible link as real. Reviewers from statistics or information fusion would ask for them.
3. **An error in our estimator was found and corrected.** Its penalty did not shrink as data grew, so the dependence between repeated queries was underestimated. This made closure slightly too easy.
4. **RCC is no longer recalibrated,** so the rule and Theorem 2 now match exactly.
5. **RCC+ and Theorem 3** cover uncertain parameters.
6. **Experiment 9** repeats the main comparison on new random seeds, with criteria fixed in advance. Experiment 10 tests an investigator that tries to hide a finding.

In Experiment 9, RCC met both declared criteria: it was safe in 24 of 24 conditions (largest attack share 2.7%, upper limit 3.4%) and closed at least 56% as many alerts as the oracle. Counts reached 6.9% and linkage averaging 5.9%.

# 5. The weak points a reviewer may press

1. **The simple rule is a strong competitor.** Taking every possible link as real was also safe in all 24 simulated conditions and closed more alerts than RCC (23% against 19%). Experiment 10 tried to defeat it and did not. The case for RCC rests on three things: a guarantee that also covers conflicting evidence, Proposition 3, and one real environment (SOCBED), where repeats made 17.4% of investigations newly closable under the simple rule and 1.0% under RCC. That last comparison was not planned in advance. The paper states all of this.
2. **The guarantee needs a correct evidence model.** RCC+ relaxes this only for uncertain parameters, not for a wrong model.
3. **Safety is shown on simulated alerts.** The real alerts support the claim about repeated evidence, not safe closure in a new organisation.
4. **The field moves fast.** Many of the closest works appeared in the second half of 2026. Repeat the search just before you submit.

# 6. Before submission

1. Read these in full: Bara 2026, the kanm software page, Zomlot et al. 2011, Şahin and Mert 2026, and Gao et al. 2026.
2. Ask a statistician to check the proofs of Theorems 1 to 3 and Proposition 3. They were tested numerically, which is not a proof.
3. Keep the phrase "to our knowledge" in Section 2.8.
