"""Experiment 9: confirmation of closure safety on fresh seeds, with a consistent estimator, parameter robustness and baselines from the literature."""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from triage_assure import simulator as S, risk_model as R
from triage_assure.baselines import Evidence, fit_all
from triage_assure.connected_components import component_labels
from triage_assure.provenance import adjacency
from triage_assure.robust import bracket_holds, robust_llr
from run_experiment5 import join, persistent_order, row
CFG = json.loads((ROOT / "configs/experiment9.json").read_text()); TAU = CFG["tau_D"]; sg = lambda s: 1 / (1 + np.exp(-s)); AGENT = ("M0", "AUG-M2", "DEDUP", "COARSE", "AVERAGE", "M4", "RCC", "RCC+")


def draw(rho, gen, alpha, n, rng): b = S.simulate(S.SimConfig(rho=rho, generator=gen, alpha=alpha), n, CFG["alerts_per_campaign"], rng); return b, S.random_investigation(b, *CFG["n_observations_range"], rng)
def closed(q, e, tau=TAU): return (q <= tau) & (e.o == 1).any(1)


def run(job):
    rho, gen, rep = job; rng = np.random.default_rng(zlib.crc32(repr((CFG["seed"], rho, gen, rep)).encode())); c = CFG["campaigns"]; a0 = CFG["source_alpha"]; k = len(CFG["augmentation_alphas"]); E = lambda x: Evidence.from_batch(*x)
    T, C = draw(rho, gen, a0, c["train"], rng), draw(rho, gen, a0, c["calibration"], rng); mix = [join([E(draw(rho, gen, a, max(1, c[p] // k), rng)) for a in CFG["augmentation_alphas"]]) for p in ("train", "calibration")]
    F, info = fit_all(E(T), E(C), mix, crc_risk=CFG["crc_joint_risk"], clusters=T[0].campaign, rng=np.random.default_rng(rep), set_size=CFG["parameter_set"]["bootstrap_refits"], partition_alpha=CFG["linkage_averaging_alpha"]); m, pl = info.pop("_rcc"); info.update(platt_a=pl[0], platt_b=pl[1]); O = R.oracle_model(S.SimConfig(rho=rho, generator=gen)); rows = []
    for a in CFG["target_alphas"]:
        b, o = draw(rho, gen, a, c["test"], rng); e = E((b, o)); g = b.latent["group"]; ta = adjacency(b.meta, "true", true_group=g); ok = bracket_holds(e.certain, e.upper, g, e.p); t = sg(O.prior_logit + robust_llr(O, o, e.certain, e.upper)); P = {n: f(e) for n, f in F.items()}; P["RCC-true"] = t; P["oracle"] = sg(O.posterior_logit(o, component_labels(ta, e.p), b.tier)); P["CRC"] = P["M0"]; base = {"part": "level", "rho": rho, "generator": gen, "replicate": rep, "alpha": a, "obs_per_activity": np.mean([p.sum() / len(set(x[p])) for x, p in zip(g, e.p)])}
        for n, q in P.items(): d = closed(q, e, info["crc_tau"] if n == "CRC" else TAU); rows.append({**base, "method": n, **row(q, d, b.y), "bracket_failed_closed": int((d & ~ok).sum()), "parameter_failed_closed": int((d & ok & (t > TAU)).sum())})
        d, r = closed(P["COARSE"], e), P["RCC"] > P["COARSE"] + 1e-12; rows.append({**base, "method": "COARSE-not-RCC", **row(P["COARSE"], d & ~closed(P["RCC"], e), b.y), "bracket_failed_closed": int(r.sum()), "parameter_failed_closed": len(r)})      # closures that only the maximum prevents
    if gen == "copy":
        for a in CFG["persistent_agent"]["alphas"]:
            b, _ = draw(rho, gen, a, c["test"], rng); n, Q = b.outcome.shape; ta = adjacency(b.meta, "true", true_group=b.latent["group"]); order = persistent_order(b, rng); rank = np.empty_like(order); np.put_along_axis(rank, order, np.arange(Q)[None], 1); done = {}
            for d in range(CFG["persistent_agent"]["min_depth"], CFG["persistent_agent"]["max_depth"] + 1):
                e = Evidence.from_batch(b, np.where(rank < d, b.outcome, -1)); P = {x: F[x](e) for x in AGENT}; P["oracle"] = sg(O.posterior_logit(e.o, component_labels(ta, e.p), b.tier))
                for x, q in P.items(): done[x] = done.get(x, np.zeros(n, bool)) | closed(q, e)
            for x, z in done.items(): rows.append({"part": "agent", "rho": rho, "generator": gen, "replicate": rep, "alpha": a, "method": x, **row(np.zeros(n), z, b.y)})
    return rows, {"rho": rho, "generator": gen, "replicate": rep, **info}


def jobs(): return [(r, g, k) for r in CFG["rho_grid"] for g in CFG["generators"] for k in range(CFG["replicates"])]
def collect(res, out): pd.DataFrame([x for a in res for x in a[0]]).to_csv(out / "exp9_replicates.csv", index=False); pd.DataFrame([a[1] for a in res]).to_csv(out / "exp9_fits.csv", index=False)
