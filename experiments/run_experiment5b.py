"""Experiment 5b: which part of RCC carries the guarantee? Same data as Experiment 5, four variants of the rule."""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from triage_assure import simulator as S, risk_model as R
from triage_assure.baselines import Evidence, effective_threshold, fit_rcc
from triage_assure.calibration import apply_platt, fit_platt
from triage_assure.robust import bracket_holds, robust_llr
import run_experiment5 as E5
CFG = E5.CFG; TAU = E5.TAU


def run(job):
    rho, gen, rep = job; rng = np.random.default_rng(zlib.crc32(repr((CFG["seed"], rho, gen, rep)).encode())); c = CFG["campaigns"]; E = lambda x: Evidence.from_batch(*x)
    tr, ca = (E(E5.draw(rho, gen, CFG["source_alpha"], c[k], rng)) for k in ("train", "calibration")); k = len(CFG["augmentation_alphas"])
    for p in ("train", "calibration"):                          # drawn only to keep the random stream of Experiment 5
        for a in CFG["augmentation_alphas"]: E5.draw(rho, gen, a, max(1, c[p] // k), rng)
    m, pl, n = fit_rcc(tr, ca, None, 0); true = R.oracle_model(S.SimConfig(rho=rho, generator=gen)); score = lambda mod, e: mod.prior_logit + robust_llr(mod, e.o, e.certain, e.upper); own = fit_platt(score(m, ca), ca.y); rows = []
    for a in CFG["target_alphas"]:
        b, o = E5.draw(rho, gen, a, c["test"], rng); e = E((b, o)); s, t = score(m, e), score(true, e); ok = bracket_holds(e.certain, e.upper, b.latent["group"], e.p)
        for name, q in (("RCC", apply_platt(pl, s)), ("RCC-raw", apply_platt((0., 1.), s)), ("RCC-self", apply_platt(own, s)), ("RCC-true", apply_platt((0., 1.), t))):
            d = E5.closed(q, e); rows.append({"rho": rho, "generator": gen, "replicate": rep, "alpha": a, "method": name, **E5.row(q, d, b.y), "n_bracket_failed_closed": int((d & ~ok).sum())})
    return rows, {"rho": rho, "generator": gen, "replicate": rep, "certain_pairs": n, "platt_a": pl[0], "platt_b": pl[1], "tau_effective": effective_threshold(pl, TAU), "self_a": own[0], "self_b": own[1], "tau_effective_self": effective_threshold(own, TAU), "kappa": m.info["kappa"], "theta0": m.info["theta"][0], "theta1": m.info["theta"][1]}


def jobs(): return E5.jobs()
def collect(res, out): pd.DataFrame([x for a in res for x in a[0]]).to_csv(out / "exp5b_replicates.csv", index=False); pd.DataFrame([a[1] for a in res]).to_csv(out / "exp5b_fits.csv", index=False)
