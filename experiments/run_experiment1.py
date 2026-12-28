"""Experiment 1: does component structure improve held-out risk estimates? One CSV row per replicate x condition x model."""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from scipy.special import logit
from triage_assure import simulator as S, risk_model as R, metrics as M
from triage_assure.provenance import adjacency
from triage_assure.connected_components import component_labels, features, design
from triage_assure.calibration import fit_platt, apply_platt
CFG = json.loads((ROOT / "configs/experiment1.json").read_text())
OUT = ROOT / "results/metrics"


def pair_scores(adj, lab, true, present):
    iu = np.triu_indices(adj.shape[1], 1); pp = (present[:, :, None] & present[:, None])[:, iu[0], iu[1]]
    t = true[:, iu[0], iu[1]][pp]; same = ((lab[:, :, None] == lab[:, None]))[:, iu[0], iu[1]][pp]; e = adj[:, iu[0], iu[1]][pp]
    pr = lambda x: (float((x & t).sum() / max(x.sum(), 1)), float((x & t).sum() / max(t.sum(), 1)))
    ep, er = pr(e); cp, cr = pr(same)
    return {"edge_precision": ep, "edge_recall": er, "component_precision": cp, "component_recall": cr,
            "component_f1": 2 * cp * cr / max(cp + cr, 1e-12)}


def run(job):
    kind, rho, gen, policy, iou, pid, struct, rep = job
    ss = zlib.crc32(repr((CFG["seed"], rho, gen, pid, struct, rep)).encode())   # same data for every edge policy
    rng = np.random.default_rng(ss); c = CFG["campaigns"]; m = CFG["alerts_per_campaign"]
    cfg = S.SimConfig(rho=rho, generator=gen, p_id_visible=pid, group_structure=struct, single_tier=True)
    D = {}
    for part in ("train", "calibration", "test"):     # partitions hold disjoint, freshly drawn campaigns
        b = S.simulate(cfg, c[part], m, rng); o = S.random_investigation(b, *CFG["n_observations_range"], rng); p = o >= 0
        a = adjacency(b.meta, policy, iou, id_known=p, true_group=b.latent["group"]); l = component_labels(a, p)
        ta = adjacency(b.meta, "true", true_group=b.latent["group"]); tl = component_labels(ta, p)
        D[part] = dict(b=b, o=o, a=a, l=l, tl=tl, ta=ta, p=p, f=features(o, a, l, b.meta.source), y=b.y)
    tr, ca, te = D["train"], D["calibration"], D["test"]; rows, preds = [], {}
    fits = {k: ("lr", k) for k in ("M0", "M1", "M2", "M3")}
    if kind == "gbm": fits = {k: ("gbm", k) for k in fits}
    for name, (alg, fs) in fits.items():
        X = {k: design(D[k]["f"], fs) for k in D}
        est = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000)) if alg == "lr" else HistGradientBoostingClassifier(max_iter=80, learning_rate=.06, max_leaf_nodes=8, min_samples_leaf=40, random_state=0)
        est.fit(X["train"], tr["y"]); s = {k: logit(np.clip(est.predict_proba(X[k])[:, 1], 1e-9, 1 - 1e-9)) for k in ("calibration", "test")}
        preds[name] = apply_platt(fit_platt(s["calibration"], ca["y"]), s["test"])
    extra = {}
    if kind != "gbm":
        cc = R.fit_component(tr["o"], tr["l"], tr["y"], tr["b"].tier)
        s = {k: cc.posterior_logit(D[k]["o"], D[k]["l"], D[k]["b"].tier) for k in ("calibration", "test")}
        preds["M4"] = apply_platt(fit_platt(s["calibration"], ca["y"]), s["test"]); extra["M4"] = {"rho_hat": cc.info["rho_hat"], "converged": cc.info["converged"]}
    q = 1 / (1 + np.exp(-R.oracle_model(cfg).posterior_logit(te["o"], te["tl"], te["b"].tier))); preds["oracle"] = q
    ps = pair_scores(te["a"], te["l"], te["ta"], te["p"])
    z = te["b"].latent["z"] - S.THETA[te["y"], 1][:, None]; iu = np.triu_indices(16, 1)
    pz = (z[:, :, None] * z[:, None])[:, iu[0], iu[1]] / .16; tt = te["ta"][:, iu[0], iu[1]]
    for name, pr in preds.items():
        rows.append({"study": kind, "rho": rho, "generator": gen, "policy": policy, "iou": iou, "p_id": pid, "structure": struct, "replicate": rep, "model": name,
                     "brier": M.brier(pr, te["y"]), "log_loss": M.log_loss(pr, te["y"]), "ece": M.ece(pr, te["y"]), "auroc": roc_auc_score(te["y"], pr), "auprc": average_precision_score(te["y"], pr),
                     "same_group_corr": float(pz[tt].mean()), "diff_group_corr": float(pz[~tt].mean()), **ps, **extra.get(name, {})})
    keep = None
    if kind == "sweep" and gen == "copy" and rho in (0.0, .5, .75):
        keep = pd.DataFrame({"rho": rho, "replicate": rep, "campaign": te["b"].campaign, "y": te["y"], **{k: v.round(5) for k, v in preds.items()}})
    sizes = None
    if kind == "sweep" and gen == "copy" and rho == .5:
        f = lambda l: np.bincount([v for r in l for v in np.unique(r[r >= 0], return_counts=True)[1]], minlength=17)
        sizes = pd.DataFrame({"replicate": rep, "size": range(17), "observed_graph": f(te["l"]), "true_groups": f(te["tl"])})
    return rows, keep, sizes


def jobs():
    n, pol, io = CFG["replicates"], CFG["primary_edge_policy"], CFG["primary_iou"]
    J = [("sweep", r, g, pol, io, .6, "crp", k) for r in CFG["rho_grid"] for g in CFG["generators"] for k in range(n)]
    for p, i in [("true", io), ("id_only", io), ("entity_time", io), ("union", io), ("same_host", io), ("same_source", io), ("id_first", .01), ("id_first", .1), ("id_first", .5), ("id_first", .75)]:
        J += [("edges", .5, "copy", p, i, .6, "crp", k) for k in range(n)]
    J += [("idvis", .5, "copy", pol, io, v, "crp", k) for v in (0., .3, .9) for k in range(n)]
    J += [("pairs", .5, "copy", pol, io, .6, "pairs", k) for k in range(n)]
    J += [("gbm", r, "copy", pol, io, .6, "crp", k) for r in (0., .5, .75) for k in range(n)]
    return J


def collect(res, out):
    pd.DataFrame([r for a in res for r in a[0]]).to_csv(out / "exp1_replicates.csv", index=False)
    pd.concat([a[1] for a in res if a[1] is not None]).to_csv(out / "exp1_predictions.csv.gz", index=False)
    pd.concat([a[2] for a in res if a[2] is not None]).to_csv(out / "exp1_component_sizes.csv", index=False)
