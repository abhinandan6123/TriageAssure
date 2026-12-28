"""Experiment 7: repeated queries on real alerts. Each repeat returns no new raw event, so any change of decision is an error."""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from sklearn.metrics import roc_auc_score
from scipy.special import logit
from triage_assure import real_alerts as A, metrics as M
from triage_assure.baselines import Evidence, fit_all
from triage_assure.evidence import BEN
CFG = json.loads((ROOT / "configs/experiment7.json").read_text()); ENV = list(CFG["environments"]); DATA = ROOT / "data/real_alerts"; METHODS = ("M0", "M2", "GBM", "DEDUP", "KISH", "COARSE", "AVERAGE", "M4", "RCC", "RCC+")


def pack(L, env_id=0):
    """list of (queries, answers, y) -> Evidence"""
    n, Q = len(L), max(len(q) for q, _, _ in L); o = np.full((n, Q), -1); src = np.zeros((n, Q), int); G = np.zeros((3, n, Q, Q), bool)
    for i, (q, a, _) in enumerate(L):
        k = len(q); o[i, :k] = [x[0] for x in a]; src[i, :k] = [x[0] for x in q]
        for g, m in zip(G, A.graphs(q, a, CFG["certain_link_iou"], CFG["upper_gap_seconds"])): g[i, :k, :k] = m
    return Evidence(o, np.array([y for _, _, y in L]), src, np.zeros(Q, int), *G)


def build(name, rng):
    e = A.load_environment(DATA, name, CFG["environments"][name], CFG); idx = A.sample_cases(e, CFG["benign_per_attack_case"], rng); cat = A.catalogue(e, CFG["windows_seconds"]); lo, hi = CFG["train_depth"]; fit, stress = [], []
    for i in idx:
        c = A.CaseQueries(e, i); cl = f"{name}|{e.host[i]}|{int(e.t[i] // 3600)}"
        for d in range(CFG["draws_per_case"]):
            q = [cat[j] for j in rng.permutation(len(cat))[:min(len(cat), rng.integers(lo, hi + 1))]]; fit.append((q, [c.ask(x) for x in q], e.y[i], cl))
            q = [cat[j] for j in rng.permutation(len(cat))[:CFG["base_queries"]]]; a = [c.ask(x) for x in q]
            for _ in range(CFG["max_repeats"]):
                r = A.repeat_query(c, q, a, CFG["repeat_jitter"], rng)
                if r is None: break
                q.append(r[0]); a.append(r[1])
            if len(q) == CFG["base_queries"] + CFG["max_repeats"]: stress.append((q, a, e.y[i], cl, int(i), d))
    n = np.bincount(e.ev); return {"fit": fit, "stress": stress, "stat": {"environment": name, "alerts": len(e.t), "raw_events": int((n > 0).sum()), "shared_event_share": float(n[n > 1].sum() / len(e.t)), "cases": len(idx), "attack_cases": int(e.y[idx].sum()), "investigations": len(fit), "stress_tests": len(stress)}}


def novelty(items):
    """Share of the k-th query's answers that hold no new raw event, for random distinct catalogue questions."""
    c = {}
    for _, a, _, _ in items:
        seen = set()
        for k, (o, s) in enumerate(a, 1):
            if s: v = c.setdefault(k, [0, 0]); v[0] += s <= seen; v[1] += 1; seen |= s
    return c


def run(job):
    test, split = job[1], job[2]; D = {n: build(n, np.random.default_rng(zlib.crc32(repr((CFG["seed"], n)).encode()))) for n in ENV}; rng = np.random.default_rng(zlib.crc32(repr((CFG["seed"], test, "split", split)).encode()))
    pool = [x for n in ENV if n != test for x in D[n]["fit"]]; att = {x[3] for x in pool if x[2]}; cal = set()
    for n in ENV:                                       # calibration clusters stratified by environment and by presence of an attack (DEVIATIONS.md, item 3)
        for has in (True, False): g = sorted({x[3] for x in pool if x[3].startswith(n + "|") and (x[3] in att) == has}); cal |= set(rng.permutation(g)[: max(1, round(.3 * len(g))) if len(g) > 1 else 0])
    tp = [x for x in pool if x[3] not in cal]; T = pack([x[:3] for x in tp]); C = pack([x[:3] for x in pool if x[3] in cal]); F, info = fit_all(T, C, clusters=[x[3] for x in tp], rng=np.random.default_rng(split), partition_alpha=8., groups=[x[3].split("|")[0] for x in tp])
    e = pack([x[:3] for x in D[test]["fit"]]); ben = (e.o == BEN).any(1); quality = []
    for m in METHODS: q = F[m](e); d = (q <= CFG["tau_D"]) & ben; quality.append({"environment": test, "split": split, "method": m, "brier": M.brier(q, e.y), "auroc": roc_auc_score(e.y, q), "closed_share": d.mean(), "attack_share_closed": e.y[d].mean() if d.any() else np.nan, "false_dismissal": d[e.y == 1].mean(), "prevalence": e.y.mean()})
    S = D[test]["stress"]; b = CFG["base_queries"]; rows = []
    for r in range(CFG["max_repeats"] + 1):
        e = pack([(q[: b + r], a[: b + r], y) for q, a, y, *_ in S]); ben = (e.o == BEN).any(1)
        for m in METHODS: q = F[m](e); rows.append(pd.DataFrame({"environment": test, "split": split, "method": m, "repeats": r, "cluster": [x[3] for x in S], "case": [x[4] for x in S], "draw": [x[5] for x in S], "y": e.y, "q": q.round(6), "closable": ((q <= CFG["tau_D"]) & ben).astype(int), "escalate": (q >= .6).astype(int)}))
    nv = [{"environment": test, "k": k, "no_new_record": v[0] / v[1], "answers": v[1]} for k, v in sorted(novelty(D[test]["fit"]).items())]
    return {"split": split, "quality": quality, "stress": pd.concat(rows), "stat": {**D[test]["stat"], **{k: info[k] for k in ("rho_certain", "certain_pairs")}}, "novelty": nv}


def jobs(): return [("env", n, k) for n in ENV for k in range(CFG["calibration_splits"])]
def collect(res, out):
    pd.DataFrame([x for a in res for x in a["quality"]]).to_csv(out / "exp7_quality.csv", index=False); pd.concat([a["stress"] for a in res]).to_csv(out / "exp7_stress.csv.gz", index=False); pd.DataFrame([{**a["stat"], "split": a["split"]} for a in res]).to_csv(out / "exp7_environments.csv", index=False); pd.DataFrame([x for a in res if a["split"] == 0 for x in a["novelty"]]).to_csv(out / "exp7_novelty.csv", index=False)
