% TriageAssure Execution Guide

# 1. Status

The IEEE manuscript is now the main version. Its results are complete, and nothing has to be run before you read it. Two experiments with real language models are ready for you to run on a GPU. Section 6 describes the more important one. The code lets you, a co-author or a reviewer reproduce every number, up to a difference of one in the last printed digit for a few of them.

| File | Purpose |
|---|---|
| TriageAssure_IEEE_manuscript.pdf | Two-column manuscript, 12 pages. Sources are in manuscript/ieee/build |
| TriageAssure_IEEE_supplement.pdf | Full result tables, declared criteria and remarks on the proofs |
| TriageAssure_submission_dossier.docx | Traceability, status of each result, novelty matrix, reviewer reports and checklist |
| TriageAssure_checkpoint_report.docx | Evidence for your nine checkpoints, equation map, corrections, results of Experiments 18 to 22 |
| kaggle_notebook_agents.ipynb | Notebook for the investigator experiment with language models (section 6) |
| TriageAssure_APRDC_audit_and_proofs.docx | Audit of every theorem, AP-RDC proofs, new experiments and their limits |
| TriageAssure_novelty_report.docx | What is new, what is not, and the closest studies |
| triage_assure.zip | Code, configurations, raw results, tests and manuscript sources |
| kaggle_notebook.ipynb | Notebook for the steps below (also inside the ZIP) |
| kaggle_notebook_llm.ipynb | Notebook for the older test of repeated evidence (Experiment 8) |
| TriageAssure_manuscript_filled.docx | Earlier long version in Word |
| TriageAssure_manuscript_keyed.docx | Same text with a yellow tag such as [K012] for every result |
| TriageAssure_manuscript_LLM_filled.docx | Manuscript with Section 7.7 added; its new results stay yellow until you run Experiment 8 |

# 2. Run on Kaggle

1. Create a Kaggle dataset and upload **triage_assure.zip**. Kaggle unpacks it.
2. Create a notebook, choose **File, Import Notebook**, and upload **kaggle_notebook.ipynb**.
3. Add your dataset as an input. Set the accelerator to **None** and turn internet access **on**. Experiment 7 downloads about 6 MB of public alerts and checks them.
4. Run cells 1 and 2 (a quick check), then cell 3 (everything), then cell 5.
5. Download **outputs.zip**. The rebuilt manuscript is in its triage_assure/manuscript folder.

# 3. Run on your own computer

Use Python 3.11 or later. In the unpacked folder:

    pip install -r requirements.txt
    python run_all.py --smoke
    python run_all.py --stages test exp1 exp2 exp3 exp6 exp7 exp9 exp10 finish

# 4. What each stage does

| Stage | Content | Section (long version, unless IEEE is named) | Time on 2 cores |
|---|---|---|---|
| test | 162 automatic tests, including one for each row of Table A1 | 4, Appendix A | 4 min |
| exp1 | Count, aggregate and component representations | 7.5 | 3 min |
| exp2 | Query schedulers | 7.6 | 18 min |
| exp3 | First redundancy-shift study | Archive only | 3 min |
| exp6 | Degraded metadata | 7.3 | 8 min |
| exp7 | Repeated queries on real alerts | 7.4 | 6 min |
| exp9 | Main result: closure safety, all baselines, persistent agent | 7.1, 7.2 | 23 min |
| exp10 | Investigator that tries to hide a finding | 7.2 | 14 min |
| exp11 | AP-RDC: risk budget, coverage, damaged provenance, shift, real transfer, scaling (Experiments 11 to 15) | Audit report | 58 min |
| exp13b | AP-RDC: attacks with more diverse evidence | Audit report | 3 min |
| exp16 | Does fitting on certain links bias the model, and does the adjusted estimator help? | IEEE 8.9 | 9 min |
| exp17 | Three rule-based investigators with and without certification | IEEE 8.6 | 4 min |
| exp18 | Calibrated parameter region, certified maximum, certificate errors, real alerts (Experiments 18 to 22) | IEEE 8.3, 8.7 | 100 min |
| exp17llm | Language-model investigators with and without certification, GPU | IEEE, extra section | See section 6 |
| exp5, exp5b | Optional: development runs replaced by exp9 | None | 15 min |
| exp4 | Optional: all eight AIT-ADS scenarios | None yet | See section 7 |
| exp8 | Do language models count repeated evidence? GPU | 7.7 | Not measured |
| finish | Statistics, figures, tags and manuscript | All | 1 min |

Run one stage with, for example, python run_all.py --stages exp9 finish.

# 5. Limits, checkpoints and memory

**Time.** The program stops cleanly after 11 hours, inside your 11.5-hour limit. A full run on the processor needs about four and a half hours on two cores.

**Checkpoints.** Every finished job is saved at once in the checkpoints folder. To continue in a new session, add the earlier output as an input and add this option:

    --resume-from /kaggle/input/YOUR_SAVED_OUTPUT

Use only your own checkpoints, because these files can run code when opened.

**Memory.** If a worker is killed for lack of memory, finished jobs are kept and the rest are retried with half as many workers.

**GPU quota.** Only exp8 and exp17llm use a GPU.

# 6. Language-model investigators (your next step)

This experiment puts real language models in place of the scripted investigators. It uses three designs: a tool-using agent, iterative retrieval, and a team with a challenger and a judge. It was not run while preparing these files, because no GPU was available. The whole path, from the agents to the finished table, was rehearsed with a scripted stand-in.

1. Upload the new **triage_assure.zip** as a Kaggle dataset.
2. Import **kaggle_notebook_agents.ipynb** and add the dataset as an input.
3. Set the accelerator to **GPU T4 x2**, not P100. Turn internet access **on**. The two models are downloaded from Hugging Face, about 16 GB each.
4. Run cells 1 to 6 in order. The running time has not been measured. After its first batch, each model prints the time that the batch took. There are 280 batches per GPU, so the run fits one 11-hour session if a batch takes about 140 seconds or less on average. The program stops cleanly after 11 hours.
5. If it stops at the time limit, run cell 5, save the output, add it as an input, and resume as in section 5.
6. Download agent_results_small.zip from cell 6. It holds only the results, about 1 MB in the rehearsal, and is enough to fill the manuscript. If you prefer to do that yourself, unpack outputs_agents.zip on a computer with LaTeX and run the command below. The new table is then filled in main_agents.pdf, which stays at 12 pages.

    python manuscript/ieee/build_ieee.py --agents

**Read before you use the result.**

- The rules were fixed in configs/experiment17.json before any run. Do not change prompts, models or limits after seeing results. If you must, record it in documentation/DEVIATIONS.md.
- About 400 cases per arm cannot prove a 4% limit. Report the intervals and describe the comparison.
- The abstract and the conclusion do not mention language-model results. Add them only after the run, whatever they show.
- If more than about 10% of replies are invalid (column invalid_replies in exp17_llm_summary.csv), report it in the text.

The older Experiment 8 tests a simpler question: do language models mistake repeated evidence for corroboration? Run kaggle_notebook_llm.ipynb in the same way. Its result fills Section 7.7 of the long Word version.

# 7. Optional: all eight AIT-ADS scenarios

The paper uses one AIT-ADS scenario. A replication on all eight would strengthen Section 7.4, and a reviewer may ask for it. Cell 4 of kaggle_notebook.ipynb downloads the data from Zenodo and runs it. The rule was fixed in configs/experiment4.json. This stage has been tested only on artificial files in the published format. It covers the models M0 to M4 but not RCC. If you use it, add its results to the text yourself.

# 8. How results reach the manuscript

**IEEE version.** Edit manuscript/ieee/main_template.tex. The script experiments/make_ieee_keys.py computes every value and table row, and manuscript/ieee/build_ieee.py inserts them and builds the PDF. A missing value or reference stops the build. For Overleaf, upload the files in manuscript/ieee/build.

**Long Word version.**

1. manuscript/key_map.csv links each tag to a named result.
2. results/keys.csv holds each result, its value and its source file.
3. manuscript/fill_manuscript.py replaces the tags and inserts the figures.

The three block diagrams are drawn by experiments/draw_diagrams.py. The finish stage does not redraw them, because their layout needs the free Inter font. Vector versions (PDF) are in results/figures.

In manuscript_source.md, equations, tables and figures carry names such as @E:rcc. The builder numbers them, so you can add or move one without renumbering.

To change the wording, edit manuscript/manuscript_source.md and run the two commands below. The first needs pandoc; add --llm to it for the version with Section 7.7. If you prefer to edit in Word, do so last, because filling creates the file again.

    python manuscript/build_keyed_manuscript.py
    python manuscript/fill_manuscript.py

# 9. Before submission

1. **Read the closest studies in full.** The novelty report lists them. Most were read as automatic summaries while drafting, and some older works are described from general knowledge of them.
2. **Have the proofs checked** by a colleague in statistics. They were tested numerically, which is not a substitute.
3. **Check the reuse terms of the real alerts.** The publishers' repository states no licence, so the ZIP does not contain the files. It downloads them.
4. **Complete the declarations:** funding, competing interests, contributions, repository link and AI assistance.
5. **Choose a licence** for your code and a journal template. The Word file is single-column.
6. **Compare with your original Phase 2 code,** which was not available for this work.

# 10. Questions reviewers are likely to ask

| Question | Where the paper answers it |
|---|---|
| What is new compared with Bara (2026)? | Sections 2.8 and 4.2. Theorem 1 extends it to closure decisions; the closure rule, its bound and Proposition 3 are separate |
| Why not take every possible link as real? | Sections 4.6 and 7.1. It was safe in simulation and closes more alerts. It has no guarantee when evidence conflicts, and repeats misled it in SOCBED |
| Why not average over groupings? | Section 7.1. It was unsafe in 5 of 24 conditions |
| Did RCC meet its own criteria? | Section 7.1. Yes. Safe in 24 of 24 conditions, and at least 56% as many closures as the oracle |
| Why was the experiment repeated? | Section 6.3 and Section 9. An estimator error was found and corrected |
| Does it work in a real centre? | Section 7.4 says this is not shown, and why |
| Is the simulator matched to the model? | Sections 6.1 and 7.1. The copula generator is not |
| Where is the language model? | Nowhere yet. The IEEE version says so in its limitations. Run section 6 of this guide |
