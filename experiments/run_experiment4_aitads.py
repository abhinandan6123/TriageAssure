"""Experiment 4: real alert telemetry (AIT-ADS), leave-one-scenario-out. Stage 1 parses each scenario; stage 2 runs each fold."""
import sys, json, os, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from scipy.special import logit
from triage_assure import aitads as A, risk_model as R, metrics as M
from triage_assure.connected_components import component_labels, features, design
from triage_assure.calibration import fit_platt, apply_platt
from triage_assure.evidence import BEN, MAL
CFG = json.loads((ROOT / "configs/experiment4.json").read_text()); SC = CFG["scenarios"]
def data_dir(): return os.environ.get("TA_AIT_DIR", "")
def cache(): return pathlib.Path(os.environ.get("TA_CACHE", ROOT / "checkpoints")) / "ait_cache"


def parse(job):
    sc = job[1]; d = A.parse_scenario(data_dir(), sc); cache().mkdir(parents=True, exist_ok=True); tmp = cache() / f"{sc}.tmp.npz"
    u, inv = np.unique(d["sig"].astype(str), return_inverse=True); np.savez_compressed(tmp, t=d["t"], host=d["host"], det=d["det"], sig=inv.astype(np.int32), names=u); os.replace(tmp, cache() / f"{sc}.npz")
    return {"scenario": sc, "records": d["n_total"], "used": len(d["t"]), "unusable": d["n_bad"], "hosts": d["n_hosts"], "signatures": len(u)}


def load(sc):
    z = np.load(cache() / f"{sc}.npz"); return {"t": z["t"], "host": z["host"], "det": z["det"], "code": z["sig"], "names": z["names"]}


def investigate(c, rng):
    n, q = c.outcome.shape; lo, hi = CFG["n_observations_range"]; return np.where(rng.random((n, q)).argsort(1).argsort(1) < rng.integers(lo, hi + 1, n)[:, None], c.outcome, -1)


def pair_correlation(c, adj):
    """Residual correlation of 'suspicious' between two answered queries, given Y and the query."""
    x = np.where(c.outcome <= BEN, (c.outcome == MAL).astype(float), np.nan); r = np.full_like(x, np.nan)
    for y in (0, 1):
        m = c.y == y; mu = np.nanmean(x[m], 0); sd = np.sqrt(mu * (1 - mu)); r[m] = (x[m] - mu) / np.where(sd > 1e-6, sd, np.nan)
    i, j = np.triu_indices(x.shape[1], 1); p = r[:, i] * r[:, j]; L = adj[:, i, j]; ok = np.isfinite(p)
    return [float(p[ok & s].mean()) if (ok & s).any() else np.nan for s in (L, ~L)] + [int((ok & L).sum()), int((ok & ~L).sum())]


def fold(job):
    k = job[1]; rng = np.random.default_rng(zlib.crc32(repr((CFG["seed"], k)).encode())); test, cal = SC[k], [SC[(k + 1) % 8], SC[(k + 2) % 8]]; train = [s for s in SC if s != test and s not in cal]
    ph, src = A.load_phases(next(iter(pathlib.Path(data_dir()).rglob("labels.csv")), None) if data_dir() else None, ROOT / "configs/ait_attack_phases.json"); D = {s: load(s) for s in SC}; C = {}
    flags = lambda T: A.suspicious_signatures([D[s] for s in T], [ph[s] for s in T], CFG["suspicious_rate_ratio"]); full = flags(train)
    for s in SC:                                   # a training scenario never defines its own suspicious signatures
        i, y = A.sample_cases(D[s], ph[s], CFG["attack_cases_per_scenario"], CFG["benign_cases_per_scenario"], CFG["benign_guard_seconds"], np.random.default_rng(zlib.crc32(s.encode())))
        C[s] = A.build_cases(D[s], i, y, *(flags([t for t in train if t != s]) if s in train else full), CFG["windows"])
    del D; rows, dep = [], []; tier = np.zeros(len(A.QUERIES), int)
    for pol in CFG["edge_policies"]:
        adj = {s: C[s].adjacency(pol) for s in SC}; l = component_labels(adj[test], C[test].outcome <= BEN); sz = np.array([np.bincount(r[r >= 0]).max() if (r >= 0).any() else 0 for r in l]); cc = pair_correlation(C[test], adj[test])
        dep.append({"scenario": test, "policy": pol, "label_source": src, "cases": len(sz), "attack_cases": int(C[test].y.sum()), "linked_corr": cc[0], "unlinked_corr": cc[1], "linked_pairs": cc[2], "unlinked_pairs": cc[3],
                    "mean_largest_component": sz.mean(), "share_largest_ge3": (sz >= 3).mean(), "empty_share": (C[test].outcome == 2).mean(), "empty_share_attack": (C[test].outcome[C[test].y == 1] == 2).mean()})
        for rep in range(CFG["random_investigations_per_fold"]):
            r2 = np.random.default_rng([k, rep]); P = {}; S = {}
            for name, group in (("train", train), ("cal", cal), ("test", [test])):
                F = []; 
                for s in group: o = investigate(C[s], r2); lab = component_labels(adj[s], o >= 0); F.append((o, lab, features(o, adj[s], lab, C[s].source), C[s].y))
                S[name] = (np.vstack([f[0] for f in F]), np.vstack([f[1] for f in F]), {q: np.concatenate([f[2][q] for f in F]) for q in F[0][2]}, np.concatenate([f[3] for f in F]))
            y = S["test"][3]
            for m in ("M0", "M1", "M2", "M3"):
                e = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000)).fit(design(S["train"][2], m), S["train"][3]); f = lambda n: logit(np.clip(e.predict_proba(design(S[n][2], m))[:, 1], 1e-9, 1 - 1e-9))
                P[m] = apply_platt(fit_platt(f("cal"), S["cal"][3]), f("test"))
            m4 = R.fit_component(S["train"][0], S["train"][1], S["train"][3], tier); g = lambda n: m4.posterior_logit(S[n][0], S[n][1], tier); P["M4"] = apply_platt(fit_platt(g("cal"), S["cal"][3]), g("test")); ben = (S["test"][0] == BEN).any(1)
            for m, q in P.items():
                d = (q <= CFG["tau_D"]) & ben
                rows.append({"scenario": test, "policy": pol, "draw": rep, "model": m, "brier": M.brier(q, y), "log_loss": M.log_loss(q, y), "ece": M.ece(q, y), "auroc": roc_auc_score(y, q), "dismissed_share": d.mean(), "fdr": d[y == 1].mean(), "attack_share_dismissed": y[d].mean() if d.any() else np.nan, "rho_hat": m4.info["rho_hat"] if m == "M4" else np.nan})
    return rows, dep


def parse_jobs(): return [("parse", s) for s in SC]
def fold_jobs(): return [("fold", k) for k in range(8)]


def collect(parsed, folds, out):
    pd.DataFrame(parsed).to_csv(out / "exp4_parse_log.csv", index=False); r = pd.DataFrame([x for a in folds for x in a[0]]); r.to_csv(out / "exp4_replicates.csv", index=False); d = pd.DataFrame([x for a in folds for x in a[1]]); d.to_csv(out / "exp4_dependence.csv", index=False)
    s = r.groupby(["policy", "model", "scenario"])[["brier", "ece", "auroc", "fdr", "dismissed_share", "attack_share_dismissed"]].mean().reset_index(); rows = []
    signs = np.array(np.meshgrid(*[[-1, 1]] * 8)).reshape(8, -1).T
    for pol, g in s.groupby("policy"):
        for e in ("brier", "ece", "fdr"):
            w = g.pivot(index="scenario", columns="model", values=e)
            for a, b in (("M4", "M0"), ("M2", "M0"), ("M1", "M0"), ("M4", "M2")):
                v = (w[a] - w[b]).to_numpy(); lo, hi = M.bootstrap_ci(v); rows.append({"policy": pol, "endpoint": e, "contrast": f"{a}-{b}", "value_a": w[a].mean(), "value_b": w[b].mean(), "mean_diff": v.mean(), "ci_low": lo, "ci_high": hi, "scenarios_better": int((v < 0).sum()), "p_exact": float((np.abs((signs * v).mean(1)) >= abs(v.mean()) - 1e-15).mean())})
    c = pd.DataFrame(rows); c.to_csv(out / "exp4_contrasts.csv", index=False); s.to_csv(out / "exp4_summary.csv", index=False)
    p = CFG["primary_edge_policy"]; x = c[(c.policy == p) & (c.endpoint == "brier") & (c.contrast == "M4-M0")].iloc[0]; rho = d[d.policy == p].linked_corr.mean(); a, b = bool(x.mean_diff < 0 and x.p_exact < .05), bool(rho >= .25)
    (out / "decision_exp4.json").write_text(json.dumps({"verdict": "PURSUE" if a and b else "LIMITED" if a or b else "STOP", "m4_better": a, "linked_corr": float(rho), "p_exact": float(x.p_exact)}, indent=1))
