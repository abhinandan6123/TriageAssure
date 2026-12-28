"""Experiment 16: selection bias of the fit on certain links, and an adjusted estimator."""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
from run_experiment11 import ROOT, TAU, CAP, PER, S, R, Evidence, block_phi, component_labels, fit_component, ledger, look, robust_llr_set, SetSolver, sim, cell, L
from triage_assure.selection_adjusted import fit_selection_adjusted
from triage_assure.provenance import adjacency
CFG = json.loads((ROOT / "configs/experiment16.json").read_text()); K = np.array(CFG["blocks"])
def seeded(*k): return np.random.default_rng(zlib.crc32(repr((CFG["seed"],) + k).encode()))


def refits(fit, t, camp, rng):
    base = fit(None, None); u = np.unique(camp); out = [base]
    for _ in range(CFG["refits"]): w = np.bincount(np.searchsorted(u, rng.choice(u, len(u))), minlength=len(u))[np.searchsorted(u, camp)]; out.append(fit(w, base.info["coordinates"]))
    return out


def run(job):
    size, rho, rep = job; rng = seeded(*job); O = R.oracle_model(S.SimConfig(rho=rho)); b = sim(rho, "copy", 8., CFG[size]["campaigns"], rng); t = Evidence.from_batch(b, look(b, rng)); lab = component_labels(t.certain, t.p); true = component_labels(adjacency(b.meta, "true", true_group=b.latent["group"]), t.p)
    F = {"original": lambda w, s: fit_component(t.o, lab, t.y, t.tier, w, s), "adjusted": lambda w, s: fit_selection_adjusted(t.o, lab, t.y, w, s)}; out = []
    for n, f in {**F, "true groups": lambda w, s: fit_component(t.o, true, t.y, t.tier, w, s)}.items(): m = f(None, None); out += [{"part": "bias", "size": size, "rho": rho, "replicate": rep, "estimator": n, "block": "/".join(map(str, k)), "error": e, "rho_hat": m.info["rho_hat"]} for k, e in zip(K, block_phi(m, K) - block_phi(O, K))]
    if size == "normal":
        P = {n: refits(f, t, b.campaign, seeded("boot", *job)) for n, f in F.items()}
        for a in CFG["alphas"]:
            c = sim(rho, "copy", a, CFG["test_campaigns"], rng); e = Evidence.from_batch(c, look(c, rng)); ben = (e.o == 1).any(1)
            for n, Q in P.items():
                V = np.array([m.prior_logit for m in Q])[:, None] + robust_llr_set(Q, e.o, e.certain, e.upper, SetSolver(Q))
                for r, d in {"RCC": (V[0] <= L) & ben, "RCC+": (V.max(0) <= L) & ben, "AP-RDC": ledger(V.max(0), ben, TAU, CAP)[0]}.items(): out.append({"part": "rule", "size": size, "rho": rho, "replicate": rep, "estimator": n, "alpha": a, "method": r, **cell(d, e.y)})
    return out


def jobs(): return [("large", r, k) for r in CFG["rho"] for k in range(CFG["large"]["replicates"])] + [("normal", r, k) for r in CFG["rho"] for k in range(CFG["normal"]["replicates"])]
def collect(res, out): pd.DataFrame([x for a in res for x in a]).to_csv(out / "exp16_estimator.csv", index=False)
