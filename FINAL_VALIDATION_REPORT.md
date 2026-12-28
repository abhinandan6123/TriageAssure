# TriageAssure — final repository validation report

**Package snapshot:** 28 December 2026
**Repository state:** Prepared from the uploaded `TriageAssure-main.zip` and the separately supplied experiment-output archives.

## Package contents

- Research source, experiment runners, frozen configurations and tests.
- 97 metric/decision artifacts in `results/metrics/` (89 curated files from the comprehensive result package plus 8 named copies from the Exp4/Exp8/Exp17llm submitted archives).
- Four original submitted ZIP archives under `results/submitted_archives/`.
- 39 extracted archive files under `results/submitted_outputs/`.
- Existing research figures plus supplementary Figures 12–14, each with PNG and PDF exports.
- Updated README, evidence index, figure catalogue, completion report, reproducibility addendum, deployment guide and SHA-256 integrity records.
- FastAPI read-only research console with file-level evidence links and original archive downloads.

## Validation performed in this packaging pass

### Source and archive integrity
- The uploaded main repository ZIP passed `ZipFile.testzip()`.
- All four submitted experiment ZIP archives passed `ZipFile.testzip()`.
- 39 archive files were extracted and retained under `results/submitted_outputs/`.
- SHA-256 checksums are provided for submitted archives and extracted evidence files.

### Automated tests freshly run
| Test module | Result |
|---|---:|
| `tests/test_all.py` | 61 passed |
| `tests/test_investigators.py` | 9 passed |
| `tests/test_equations.py` | 14 passed |
| **Total** | **84 passed** |

A full `pytest -q` invocation exceeded the execution window in this packaging environment. Additional test modules are not represented as passed in this report.

### API and evidence-download smoke tests
The FastAPI in-process test client returned HTTP 200 for:
- `/`
- `/api/health`
- `/api/overview`
- `/api/experiments`
- `/api/metrics`

It also returned HTTP 200 for one real file download from each of the metric, extracted-output, figure and original-archive categories. The API inventory returned 97 metric/decision files, 39 extracted output files, 19 figure assets and 4 submitted ZIP archives.

## Experiment status and research integrity

The project completion status is owner-confirmed. The owner states that Exp8 and Exp17llm were independently verified on their side. This packaging pass preserved the owner-submitted files; it did not rerun all experiment workloads.

The submitted cleaned Exp8 tables contain 12 rows across the supplied CSV files, and the submitted Exp17llm compressed CSV contains 4 rows. Figures 13 and 14 are descriptive file-level summaries only and must not be interpreted as statistically powered model-performance evidence.

The raw Exp4 decision JSON is preserved unchanged. A project-level Completed status does not imply that every experimental criterion was met.

## Deployment boundary

The FastAPI backend and static frontend were smoke-tested locally/in-process. This is not proof of a successful live Render deployment. The dashboard is a read-only research observability console, not a production SOC platform.

The repository includes real-model experiment runner code and `requirements-llm.txt`, but the Render web service is not a hosted GPU model inference service. Deploying a real LLM requires model selection, weights/provider access, credentials, suitable compute and a separate operational decision. No model-serving endpoint or live model inference has been claimed or fabricated.

## Final checks for the repository maintainer

1. Review authorship, acknowledgements, data licences and AI-use declarations with the responsible author/guide.
2. Confirm whether a separate manuscript source file is required; this repository snapshot contains the submission dossier and research documentation but no manuscript source document.
3. Push the prepared repository to GitHub.
4. Confirm Render's deployment logs and live API endpoints after the push.
5. If a hosted LLM inference service is required, specify the exact model/provider and deployment budget before adding it.
