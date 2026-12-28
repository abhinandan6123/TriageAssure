#!/usr/bin/env python3
"""One entry point for every stage. Finished jobs are saved as they complete, so a stopped session loses nothing.

  python run_all.py --smoke                         one job per stage, about 2 minutes; writes no results
  python run_all.py --stages exp4 finish            only the optional eight-scenario replication
  python run_all.py --stages exp8 finish            the language-model experiment (GPU)
  python run_all.py                                 everything except exp8, from nothing
  python run_all.py --resume-from OLD_CHECKPOINTS   continue an earlier session
"""
import argparse, os, shutil, subprocess, sys, time
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"): os.environ.setdefault(v, "1")     # one thread per worker process
os.environ.setdefault("TA_START", str(time.time()))
from pathlib import Path
ROOT = Path(__file__).resolve().parent; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
ALL = ["test", "exp1", "exp2", "exp3", "exp5", "exp5b", "exp6", "exp7", "exp9", "exp10", "exp11", "exp13b", "exp16", "exp17", "exp18", "exp4", "exp8", "exp17llm", "finish"]
DEFAULT = [x for x in ALL if x not in ("exp5", "exp5b", "exp8", "exp17llm")]      # exp8 and exp17llm need a GPU; exp5 and exp5b are the development stage that exp9 replaces
MODULES = {"exp1": "run_experiment1", "exp2": "run_experiment2", "exp3": "run_experiment3", "exp5": "run_experiment5", "exp5b": "run_experiment5b", "exp6": "run_experiment6", "exp7": "run_experiment7", "exp9": "run_experiment9", "exp10": "run_experiment10", "exp11": "run_experiment11", "exp13b": "run_experiment13b", "exp16": "run_experiment16", "exp18": "run_experiment18"}


def find_ait(given):
    roots = [Path(given)] if given else [ROOT / "data", Path("/kaggle/input"), Path("/kaggle/working")]
    for r in roots:
        if r.exists():
            hit = next(iter(r.rglob("fox_wazuh.json")), None)
            if hit: return hit.parent
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--stages", nargs="+", default=DEFAULT, choices=ALL); p.add_argument("--workers", type=int, default=max(1, min(4, os.cpu_count() or 1))); p.add_argument("--limit-hours", type=float, default=11.0, help="stop cleanly after this many hours (default 11.0)")
    p.add_argument("--resume-from", help="folder holding an earlier session's checkpoints"); p.add_argument("--ait-dir", help="folder with <scenario>_wazuh.json and <scenario>_aminer.json"); p.add_argument("--smoke", action="store_true"); a = p.parse_args()
    from triage_assure.checkpoint import Store, TimeUp, hours_left, run_jobs
    ck, out = ROOT / "checkpoints", ROOT / "results/metrics"; os.environ["TA_CACHE"] = str(ck); py = lambda *c: subprocess.run([sys.executable, *map(str, c)], cwd=ROOT, check=True)
    if a.resume_from and not Path(a.resume_from).exists(): sys.exit(f"--resume-from: {a.resume_from} does not exist")
    status = {}
    def go(name, mod, jobs, fn, store=None): return run_jobs(fn, jobs, Store(ck, store or name, a.resume_from), a.workers, a.limit_hours)
    try:
        for s in [x for x in ALL if x in a.stages]:
            t = time.time(); print(f"\n=== {s} ===", flush=True)
            if s == "test": py("-m", "pytest", "-q")
            elif s in MODULES:
                if s in ("exp7", "exp11", "exp18") and len(list((ROOT / "data/real_alerts").glob("*.zip"))) < 7: py("experiments/fetch_real_alerts.py")
                m = __import__(MODULES[s])
                if a.smoke: m.run(m.jobs()[0]); print("one job ran correctly; no result was written")
                else:
                    m.collect(go(s, m, m.jobs(), m.run), out)
                    if s == "exp11": py("experiments/run_experiment11.py")          # Experiment 14: timed alone, in one process
                    if s == "exp18": py("experiments/run_experiment18.py")          # Experiment 22: the optimiser, timed alone
            elif s == "exp8":
                if a.smoke: py("experiments/run_experiment8.py", "--stub"); status[s] = "pipeline rehearsed with a test double; no result was written"; continue
                r = subprocess.run([sys.executable, "experiments/run_experiment8.py", "--limit-hours", str(a.limit_hours), *(["--resume-from", str(Path(a.resume_from).resolve())] if a.resume_from else [])], cwd=ROOT)
                if r.returncode == 3: raise TimeUp("Experiment 8 is unfinished; save this session's output and rerun with --resume-from")
                if r.returncode: sys.exit("Experiment 8 did not finish. Its message is above; finished batches are saved.")
                py("experiments/analyse_experiment8.py")
            elif s in ("exp17", "exp17llm"):
                llm = s == "exp17llm"
                if a.smoke and not llm: print("covered by tests/test_investigators.py"); continue
                r = subprocess.run([sys.executable, "experiments/run_experiment17.py", "--llm" if llm else "--rules", "--workers", str(a.workers), "--limit-hours", str(a.limit_hours), *(["--stub"] if a.smoke else []), *(["--resume-from", str(Path(a.resume_from).resolve())] if a.resume_from else [])], cwd=ROOT)
                if r.returncode == 3: raise TimeUp("Experiment 17 is unfinished; save this session's output and rerun with --resume-from")
                if r.returncode: sys.exit("Experiment 17 did not finish. Its message is above; finished batches are saved.")
            elif s == "exp4":
                d = find_ait(a.ait_dir)
                if d is None: print("AIT-ADS was not found, so this stage was skipped. See the execution guide, step 4."); status[s] = "SKIPPED: data not found"; continue
                os.environ["TA_AIT_DIR"] = str(d); import run_experiment4_aitads as m; print("data:", d)
                if a.resume_from:                                  # parsed scenarios are part of the checkpoint
                    for f in Path(a.resume_from).rglob("ait_cache/*.npz"): (ck / "ait_cache").mkdir(parents=True, exist_ok=True); shutil.copy2(f, ck / "ait_cache" / f.name)
                parsed = go("exp4_parse", m, m.parse_jobs()[:1] if a.smoke else m.parse_jobs(), m.parse); [print("  ", x) for x in parsed]
                if not a.smoke: m.collect(parsed, go("exp4_fold", m, m.fold_jobs(), m.fold), out)
            elif not a.smoke: py("experiments/statistical_analysis.py"); [py("experiments/analyse_experiment11.py") for _ in range((out / "exp14_scaling.csv").exists() and (out / "exp11_replicates.csv").exists())]; py("experiments/plot_figures.py"); py("experiments/make_keys.py"); [py(x) for x in ("experiments/analyse_experiment16_17.py", "experiments/analyse_experiment18.py", "experiments/make_ieee_keys.py") if (out / "exp18_coverage.csv").exists() and (out / "exp17_rules.csv.gz").exists() and (out / "exp16_estimator.csv").exists()]; py("manuscript/fill_manuscript.py")
            status[s] = f"done in {time.time() - t:.0f} s"
    except TimeUp as e: print(f"\nSTOPPED ON TIME, NOTHING LOST: {e}"); status["session"] = "stopped at the time limit"
    print("\n=== summary ==="); [print(f"{k:8s} {v}") for k, v in status.items()]; print(f"{hours_left(a.limit_hours):.2f} h of the limit left")


if __name__ == "__main__": main()
