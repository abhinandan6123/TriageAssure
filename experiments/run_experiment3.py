"""Experiment 3: redundancy shift. Fit and calibrate on one redundancy level, deploy on another."""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from scipy.special import logit
from triage_assure import simulator as S, risk_model as R, metrics as M
from triage_assure.provenance import adjacency
from triage_assure.connected_components import component_labels, features, design
from triage_assure.calibration import fit_platt, apply_platt
from triage_assure.evidence import BEN
CFG = json.loads((ROOT / "configs/experiment3.json").read_text())


def draw(cfg, part, rng):
    b = S.simulate(cfg, CFG["campaigns"][part], CFG["alerts_per_campaign"], rng); o = S.random_investigation(b, *CFG["n_observations_range"], rng); p = o >= 0
    a = adjacency(b.meta, CFG["edge_policy"], CFG["iou"], id_known=p); l = component_labels(a, p)
    return dict(b=b, o=o, l=l, p=p, f=features(o, a, l, b.meta.source), y=b.y)


def run(job):
    rho, gen, src, dst, rep = job; rng = np.random.default_rng(zlib.crc32(repr((CFG["seed"], rho, gen, src, rep)).encode()))
    mk = lambda k: S.SimConfig(rho=rho, generator=gen, alpha=CFG["alpha"][k], single_tier=True)
    tr, ca = draw(mk(src), "train", rng), draw(mk(src), "calibration", rng)
    te = draw(mk(dst), "test", np.random.default_rng(zlib.crc32(repr((CFG["seed"], "test", rho, gen, dst, rep)).encode())))   # one test set per destination
    P = {}
    for m in ("M0", "M1", "M2", "M3"):
        e = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)).fit(design(tr["f"], m), tr["y"])
        s = [logit(np.clip(e.predict_proba(design(d["f"], m))[:, 1], 1e-9, 1 - 1e-9)) for d in (ca, te)]; P[m] = apply_platt(fit_platt(s[0], ca["y"]), s[1])
    cc = R.fit_component(tr["o"], tr["l"], tr["y"], tr["b"].tier); s = [cc.posterior_logit(d["o"], d["l"], d["b"].tier) for d in (ca, te)]
    P["M4"] = apply_platt(fit_platt(s[0], ca["y"]), s[1])
    ta = adjacency(te["b"].meta, "true", true_group=te["b"].latent["group"])
    P["oracle"] = 1 / (1 + np.exp(-R.oracle_model(mk(dst)).posterior_logit(te["o"], component_labels(ta, te["p"]), te["b"].tier)))
    y, ben, rows = te["y"], (te["o"] == BEN).any(1), []
    for m, q in P.items():
        d = (q <= CFG["tau_D"]) & ben; k = np.argsort(q, kind="stable")[: int(.3 * len(q))]
        rows.append({"rho": rho, "generator": gen, "source": src, "target": dst, "replicate": rep, "model": m, "brier": M.brier(q, y), "log_loss": M.log_loss(q, y), "ece": M.ece(q, y),
                     "calibration_slope": fit_platt(logit(np.clip(q, 1e-9, 1 - 1e-9)), y)[1], "dismissed_share": d.mean(), "attack_share_dismissed": y[d].mean() if d.any() else np.nan,
                     "mean_risk_dismissed": q[d].mean() if d.any() else np.nan, "fdr": d[y == 1].mean(), "fdr_at_70pct_escalation": np.isin(np.flatnonzero(y == 1), k).mean()})
    return rows


def jobs(): return [(r, g, s, t, k) for r in CFG["rho_grid"] for g in CFG["generators"] for s, t in CFG["transfers"] for k in range(CFG["replicates"])]
def collect(results, out): pd.DataFrame([r for a in results for r in a]).to_csv(out / "exp3_replicates.csv", index=False)
