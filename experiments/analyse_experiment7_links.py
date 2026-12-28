"""Experiment 7, added analysis: investigations that become closable under "all possible links" after repeats without a new event.
Needs the real alerts (fetch_real_alerts.py). Writes exp7_links.csv: spurious closure by environment, and how often a malicious result was present."""
import sys, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
import run_experiment7 as E
OUT = ROOT / "results/metrics"; s = pd.read_csv(OUT / "exp7_stress.csv.gz"); k = ["environment", "split", "method", "case", "draw", "cluster"]
w = s.pivot_table(index=k, columns="repeats", values="closable"); w = ((w[0] == 0) & (w[list(range(1, 9))] == 1).any(axis=1)).rename("spurious").reset_index(); T = w.groupby(["environment", "method"]).spurious.mean().reset_index(); T["clusters"] = [w[(w.environment == a.environment) & (w.method == a.method) & w.spurious].cluster.nunique() for a in T.itertuples()]; T["with_malicious_result"] = np.nan
for env in E.ENV:
    x = w[(w.environment == env) & (w.method == "COARSE") & w.spurious]; keys = set(zip(x.case, x.draw))
    if keys: D = E.build(env, np.random.default_rng(zlib.crc32(repr((E.CFG["seed"], env)).encode()))); h = [any(z[0] == 0 for z in a[: E.CFG["base_queries"]]) for _, a, _, _, c, d in D["stress"] if (c, d) in keys]; T.loc[(T.environment == env) & (T.method == "COARSE"), "with_malicious_result"] = np.mean(h)
T.to_csv(OUT / "exp7_links.csv", index=False); print(T[T.spurious > 0].round(4).to_string())
