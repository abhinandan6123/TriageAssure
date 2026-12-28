"""Experiment 6: how safety and usefulness change as provenance metadata degrade."""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from triage_assure import simulator as S
from triage_assure.baselines import Evidence, fit_all
from triage_assure.robust import bracket_holds
from run_experiment5 import closed, row
CFG = json.loads((ROOT / "configs/experiment6.json").read_text())


def run(job):
    pid, hn, rep = job; rng = np.random.default_rng(zlib.crc32(repr((CFG["seed"], pid, hn, rep)).encode()))
    def draw(alpha, n): b = S.simulate(S.SimConfig(rho=CFG["rho"], alpha=alpha, p_id_visible=pid, host_noise=hn), n, CFG["alerts_per_campaign"], rng); return b, S.random_investigation(b, 4, 14, rng)
    c = CFG["campaigns"]; T = draw(CFG["source_alpha"], c["train"]); F, info = fit_all(Evidence.from_batch(*T), Evidence.from_batch(*draw(CFG["source_alpha"], c["calibration"])), min_pairs=CFG["min_certain_pairs"], clusters=T[0].campaign, rng=np.random.default_rng(rep), partition_alpha=CFG["source_alpha"]); b, o = draw(CFG["target_alpha"], c["test"]); e = Evidence.from_batch(b, o)
    return [{"p_id": pid, "host_noise": hn, "replicate": rep, "method": m, "bracket": bracket_holds(e.certain, e.upper, b.latent["group"], e.p).mean(), "certain_pairs": info["certain_pairs"], "rho_certain": info["rho_certain"], **row(q, closed(q, e, CFG["tau_D"]), b.y)} for m in ("M0", "DEDUP", "COARSE", "AVERAGE", "M4", "RCC", "RCC+") for q in [F[m](e)]]


def jobs(): return [(p, h, k) for p in CFG["p_id_visible"] for h in CFG["host_noise"] for k in range(CFG["replicates"])]
def collect(res, out): pd.DataFrame([x for a in res for x in a]).to_csv(out / "exp6_replicates.csv", index=False)
