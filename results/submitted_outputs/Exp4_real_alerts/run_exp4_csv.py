"""Run TriageAssure Exp4 on the official CSV export of AIT-ADS (github.com/ait-aecid/alert-data-set,
alerts_csv/alerts_csv.zip). Only the input loader differs from the project's code.
Usage: python run_exp4_csv.py <project_dir> <csv_dir> <out_dir>"""
import sys, os, pathlib, pickle, json
import numpy as np, pandas as pd
proj, csv_dir, out = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
os.environ["TA_CACHE"] = str(out / "cache"); os.environ["TA_AIT_DIR"] = ""
sys.path[:0] = [str(proj / "src"), str(proj / "experiments")]
import run_experiment4_aitads as E
from triage_assure import aitads as A

def parse_csv(folder, sc):
    f = pd.read_csv(csv_dir / f"{sc}_alerts.txt", usecols=["time", "name", "ip", "short"])
    total = len(f); f = f[~f["name"].str.contains("The average number", regex=False)]
    det = f["short"].str[0].map({"W": 0, "S": 1, "A": 2}).to_numpy(np.int8)
    name = f["name"].str.replace(r"^(Wazuh|Suricata|AMiner): (?!Alert - )", "", regex=True)
    name = np.where(det == 1, f["name"], name)
    sig = np.array(["WSA"[d] + ":" + n for d, n in zip(det, name)], object)
    hosts, hi = np.unique(f["ip"].astype(str).to_numpy(), return_inverse=True)
    t = f["time"].to_numpy(float); o = np.argsort(t, kind="stable")
    return {"t": t[o], "host": hi[o].astype(np.int32), "det": det[o], "sig": sig[o], "n_total": total, "n_bad": 0, "n_hosts": len(hosts)}

A.parse_scenario = parse_csv
out.mkdir(parents=True, exist_ok=True)
def saved(name, fn):
    p = out / "cache" / name
    if p.exists(): return pickle.loads(p.read_bytes())
    r = fn(); p.parent.mkdir(exist_ok=True); p.write_bytes(pickle.dumps(r)); print("done", name, flush=True); return r
parsed = [saved(f"parse_{j[1]}.pkl", lambda j=j: E.parse(j)) for j in E.parse_jobs()]
folds = [saved(f"fold_{j[1]}.pkl", lambda j=j: E.fold(j)) for j in E.fold_jobs()]
E.collect(parsed, folds, out)

# check: do the configured phase times agree with the data set's own time_label column?
ph = json.loads((proj / "configs/ait_attack_phases.json").read_text())["phases"]; rows = []
for sc in E.SC:
    f = pd.read_csv(csv_dir / f"{sc}_alerts.txt", usecols=["time", "time_label"])
    a = A.in_phase(f["time"].to_numpy(float), ph[sc]) >= 0; b = (f["time_label"] != "false_positive").to_numpy()
    rows.append({"scenario": sc, "alerts": len(f), "agreement": (a == b).mean()})
pd.DataFrame(rows).to_csv(out / "exp4_label_check.csv", index=False)
