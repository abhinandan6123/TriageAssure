"""Scoring time per alert on one core, by number of queries."""
import sys, time, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from triage_assure import simulator as S, risk_model as R
from triage_assure.baselines import Evidence
from triage_assure.robust import robust_llr, robust_llr_set

m = R.oracle_model(S.SimConfig(rho=.75)); rows = []; K = [R.oracle_model(S.SimConfig(rho=float(r))) for r in np.linspace(.6, .9, 20)]  # RCC+ with 20 parameter vectors
for d in (6, 10, 14):
    b = S.simulate(S.SimConfig(rho=.75, alpha=2.0), 50, 20, np.random.default_rng(d)); e = Evidence.from_batch(b, S.random_investigation(b, d, d, np.random.default_rng(d)))
    for n, f in (("M4", lambda: m.llr(e.o, e.lab, e.tier)), ("RCC", lambda: robust_llr(m, e.o, e.certain, e.upper)), ("RCC+", lambda: robust_llr_set(K, e.o, e.certain, e.upper))):
        t = min((lambda s: (f(), time.perf_counter() - s)[1])(time.perf_counter()) for _ in range(3)); rows.append({"queries": d, "method": n, "ms_per_alert": 1000 * t / len(e.o)})
pd.DataFrame(rows).to_csv(ROOT / "results/metrics/runtime.csv", index=False); print(pd.DataFrame(rows))
