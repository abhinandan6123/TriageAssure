# Reproducibility report
Checked from a clean unzip of the archive: the first-version test suite (61 passed; now 86), the statistical analysis (decision file byte-identical), all figures, 9 of 870 Experiment 1 jobs and 2 of 60 Experiment 2 replicates.

- Data generation and models M0-M3 and the oracle reproduce to at least six decimals.
- M4 is fitted by L-BFGS with numerical gradients, so its Brier score can move by up to 0.00005 between runs (its effect is 0.007 at rho = 0.5 in Experiment 1 and 0.014 in Experiment 3).
- Experiment 2: see the last lines for the largest differences found.
- `results/logs/frozen_before_runs.sha256` records the configuration and specification hashes taken before the full runs. Changes after freezing are in DEVIATIONS.md.
- Environment: Python 3.13, versions pinned in requirements.txt, OMP_NUM_THREADS=1. Python 3.11 was not tested.
- Largest Experiment 2 differences in the two replicates rerun: false dismissals 0, dismissals 1 in 2,000 alerts, mean cost 0.003. Blind, aggregate and oracle arms were identical.
- Experiments 1 and 3 were rerun in full through run_all.py in a clean copy, with a deliberate stop after 511 of 870 jobs and a resume. All models except M4 agreed to better than 1e-12; M4 agreed to 5e-5.
- Experiment 4 was rehearsed on 2.6 million artificial alerts: 90 s on 2 cores, 0.75 GB of memory. No result from artificial alerts is included anywhere.
- frozen_before_runs.sha256 also holds the hashes of experiment3.json (recorded before its run) and experiment4.json (its data have not been seen).
- Second version (22 December 2026): from a clean unzip, the 86 tests, Experiments 5, 6 and 7 and the finish stage were rerun in full, with the real alerts downloaded and verified by the script. Experiment 7 was identical. In Experiments 5 and 6 the fitted likelihood moved slightly (cause as for M4 above), which changed mean rates by less than 0.1 percentage points. All verdicts were the same. Five numbers in the manuscript text changed by one unit in the last printed digit.
- Experiment 5b regenerates the data of Experiment 5 from its seeds; the deployed rule closed exactly the same share of alerts in all 720 test sets.
- The clean rerun of Experiment 5b, with the finish stage, changed one number in the manuscript by one in the last digit (worst attack share without recalibration, 3.5% against 3.6%), for the reason given for M4 above. All counts and verdicts were the same.
- Third version (22 December 2026): Experiments 1, 2, 3, 6 and 7 were rerun with the corrected estimator, and Experiments 9 and 10 were run once in full, through run_all.py. No earlier verdict changed. The earlier results are in results/archive_v2. 113 tests pass.
- Clean-copy check of the third version: all tests, the quick check and the finish stage passed; all 9,912 stored values were identical; two jobs of Experiment 9 and one of Experiment 10 were rerun and closed exactly the same alerts. The full Experiments 9 and 10 were not run a second time.
- AP-RDC stage (23 December 2026): Experiments 11 to 15 and 13b were run once in full through run_all.py; 135 tests pass.
- Clean-copy check of the AP-RDC stage: all 135 tests and the finish stage passed, and the summaries and verdicts were identical. One job each of Experiments 11, 11b, 12 and 13b was rerun. Because the fit uses numerical gradients (see the note on M4), 28 of 238 stored rows differed, by at most 3 closures in 800 alerts and by 44 of 32,855 closures in total. The full stage was not run a second time.
- Region stage (23 December 2026): Experiments 18 to 22 were run once in full through run_all.py; 162 tests pass. Six stored jobs were run again with the same code on the same machine: all 145 rows agreed in coverage, closures, attacks closed and wrong certificates. The headline values were also recomputed from the raw files without the analysis script and were the same. The full stage was not run a second time.
- tests/test_audit.py was extended by three checks after its hash was recorded. No other frozen file of this stage changed.


## Final owner confirmation and archive update (28 December 2026)

The project owner confirms that TriageAssure is complete end to end and that Experiments 8 and 17llm have been independently verified on the owner's side. The cleaned Exp8/Exp17llm submission has been included in `results/submitted_archives/` alongside the CPU, Exp4 and Exp11-family archives. This is an owner attestation; this packaging step did not rerun all experiments.

The Exp4 raw decision artifact remains unchanged to preserve the recorded experimental outcome. Its decision label is not used as a project-completion status. See `documentation/COMPLETION_STATUS.md` for the owner-confirmed close-out record.


---

## Final repository packaging addendum — 28 December 2026

This addendum supersedes older statements in earlier project snapshots that described the submitted Exp4, Exp8 or Exp17llm outputs as absent from the package. The current repository includes four owner-submitted source archives, extracted output copies, 89 curated metrics from the comprehensive result package, and eight convenience copies of Exp4/Exp8/Exp17llm files under `results/metrics/`.

### Packaging checks performed in this pass

- All four submitted source ZIP archives were opened and passed `ZipFile.testzip()`.
- The archives were extracted into `results/submitted_outputs/`; 39 files were extracted.
- Supplementary Figures 12–14 were generated from the submitted Exp4, Exp8 and Exp17llm CSV data. The figure catalogue states the data source and sample-size limitation.
- The research-console FastAPI routes `/`, `/api/health`, `/api/overview`, `/api/experiments` and `/api/metrics` returned HTTP 200 in an in-process test client.
- One metric file, one extracted output, one figure and one original ZIP archive were each downloaded through their API route and returned HTTP 200.
- Freshly rerun tests in this pass: `tests/test_all.py` (61 passed), `tests/test_investigators.py` (9 passed), and `tests/test_equations.py` (14 passed), total 84 passed. A full-suite run exceeded the execution time window; no claim is made that all test modules passed in this pass.

### Model-experiment evidence caveat

The submitted cleaned Exp8 tables contain 12 rows across the supplied CSV files, and the submitted Exp17llm compressed CSV contains 4 rows. These files are preserved as supplied. Figures 13 and 14 are descriptive artifact inventories only. The owner confirms independent verification on their side; this package does not independently rerun the real-model workloads or certify their execution environment.

### Live hosting caveat

The API and frontend were tested locally/in-process during packaging. The live Render deployment was not accessed or tested from this packaging environment. Render deployment status must be confirmed from the Render dashboard and deployed URL after pushing this repository.
