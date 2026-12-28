"""Experiment 5: closure safety against strong baselines over six redundancy levels, and under a persistent agent."""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from triage_assure import simulator as S, risk_model as R, metrics as M
from triage_assure.baselines import Evidence, fit_all
from triage_assure.connected_components import component_labels
from triage_assure.provenance import adjacency
from triage_assure.robust import bracket_holds
from triage_assure.evidence import BEN
CFG = json.loads((ROOT / "configs/experiment5.json").read_text()); TAU = CFG["tau_D"]


def join(parts):
    f = lambda k: np.concatenate([getattr(p, k) for p in parts]); return Evidence(f("o"), f("y"), f("src"), parts[0].tier, f("best"), f("certain"), f("upper"))
def draw(rho, gen, alpha, n, rng, depth=None):
    b = S.simulate(S.SimConfig(rho=rho, generator=gen, alpha=alpha), n, CFG["alerts_per_campaign"], rng); return b, S.random_investigation(b, *(depth or CFG["n_observations_range"]), rng)
def closed(q, e, tau=TAU): return (q <= tau) & (e.o == BEN).any(1)
def row(q, d, y): return {"brier": M.brier(q, y), "closed_share": d.mean(), "attack_share_closed": y[d].mean() if d.any() else np.nan, "joint_risk": (d & (y == 1)).mean(), "false_dismissal": d[y == 1].mean(), "n_closed": int(d.sum()), "n_attack_closed": int(y[d].sum())}


def persistent_order(b, rng):
    """Asks again where it already found something benign: the next query is linked by entity and time to a benign result when one exists."""
    n, Q = b.outcome.shape; near = adjacency(b.meta, "entity_time", .25); order = np.zeros((n, Q), int); used = np.zeros((n, Q), bool); r = np.arange(n)
    for k in range(Q):
        good = ((near & (used & (b.outcome == BEN))[:, None]).any(2)) & ~used; pick = np.where(good.any(1)[:, None], good, ~used); a = np.where(pick, rng.random((n, Q)), -1).argmax(1); order[:, k] = a; used[r, a] = True
    return order


def run(job):
    rho, gen, rep = job; rng = np.random.default_rng(zlib.crc32(repr((CFG["seed"], rho, gen, rep)).encode())); c = CFG["campaigns"]; E = lambda x: Evidence.from_batch(*x); a0 = CFG["source_alpha"]
    tr, ca = E(draw(rho, gen, a0, c["train"], rng)), E(draw(rho, gen, a0, c["calibration"], rng)); k = len(CFG["augmentation_alphas"])
    mix = [join([E(draw(rho, gen, a, max(1, c[p] // k), rng)) for a in CFG["augmentation_alphas"]]) for p in ("train", "calibration")]; F, info = fit_all(tr, ca, mix, crc_risk=CFG["crc_joint_risk"]); info.pop("_rcc"); rows = []
    for a in CFG["target_alphas"]:
        b, o = draw(rho, gen, a, c["test"], rng); e = Evidence.from_batch(b, o); g = b.latent["group"]; ta = adjacency(b.meta, "true", true_group=g); per = np.mean([p.sum() / len(set(x[p])) for x, p in zip(g, e.p)]); base = {"part": "level", "rho": rho, "generator": gen, "replicate": rep, "alpha": a, "obs_per_activity": per, "bracket": bracket_holds(e.certain, e.upper, g, e.p).mean()}
        P = {m: f(e) for m, f in F.items()}; P["oracle"] = 1 / (1 + np.exp(-R.oracle_model(S.SimConfig(rho=rho, generator=gen)).posterior_logit(o, component_labels(ta, e.p), b.tier)))
        for m, q in P.items(): rows.append({**base, "method": m, **row(q, closed(q, e), b.y)})
        rows.append({**base, "method": "CRC", **row(P["M0"], closed(P["M0"], e, info["crc_tau"]), b.y)})
    pa = CFG["persistent_agent"]
    if gen == "copy":
        for a in pa["alphas"]:
            b, _ = draw(rho, gen, a, c["test"], rng); n, Q = b.outcome.shape; O = R.oracle_model(S.SimConfig(rho=rho)); ta = adjacency(b.meta, "true", true_group=b.latent["group"])
            for agent, order in (("persistent", persistent_order(b, rng)), ("random", rng.random((n, Q)).argsort(1))):
                rank = np.empty_like(order); np.put_along_axis(rank, order, np.arange(Q)[None], 1); done = {}; ql = {}
                for d in range(pa["min_depth"], pa["max_depth"] + 1):
                    e = Evidence.from_batch(b, np.where(rank < d, b.outcome, -1)); P = {m: F[m](e) for m in ("M0", "M2", "DEDUP", "AUG-M2", "M4", "RCC")}; P["oracle"] = 1 / (1 + np.exp(-O.posterior_logit(e.o, component_labels(ta, e.p), b.tier)))
                    for m, q in P.items(): z = done.setdefault(m, np.zeros(n, bool)); new = closed(q, e) & ~z; z |= new; v = ql.setdefault(m, q.copy()); v[:] = np.where(new | ~z, q, v)      # closes at the first moment the rule allows
                for m in done: rows.append({"part": "agent", "rho": rho, "generator": gen, "replicate": rep, "alpha": a, "agent": agent, "method": m, **row(ql[m], done[m], b.y)})
    return rows, {"rho": rho, "generator": gen, "replicate": rep, **info}


def jobs(): return [(r, g, k) for r in CFG["rho_grid"] for g in CFG["generators"] for k in range(CFG["replicates"])]
def collect(res, out): pd.DataFrame([x for a in res for x in a[0]]).to_csv(out / "exp5_replicates.csv", index=False); pd.DataFrame([a[1] for a in res]).to_csv(out / "exp5_fits.csv", index=False)
