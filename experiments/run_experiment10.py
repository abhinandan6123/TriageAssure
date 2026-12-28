"""Experiment 10: evidence masking. Can benign activity near a malicious finding hide it from a rule that treats every possible link as real?"""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from triage_assure import simulator as S, risk_model as R
from triage_assure.baselines import Evidence, fit_all
from triage_assure.connected_components import component_labels
from triage_assure.evidence import BEN, MAL
from triage_assure.provenance import adjacency
from run_experiment5 import row
CFG = json.loads((ROOT / "configs/experiment10.json").read_text()); TAU = CFG["tau_D"]; METHODS = ("M0", "DEDUP", "COARSE", "AVERAGE", "M4", "RCC", "RCC+")


def masking_order(b, rng):
    """The investigator that Proposition 3 suggests is hardest: it repeats questions about benign activities whose windows overlap a
    malicious result, else asks beside the malicious result or repeats a benign activity, else asks at random."""
    n, Q = b.outcome.shape; over = adjacency(b.meta, "time_overlap"); near = adjacency(b.meta, "entity_time", .25); order = np.zeros((n, Q), int); used = np.zeros((n, Q), bool); r = np.arange(n)
    for k in range(Q):
        good = (near & (used & (b.outcome == BEN))[:, None]).any(2) & ~used; bad = (over & (used & (b.outcome == MAL))[:, None]).any(2) & ~used; pick = ~used
        for c in (bad, good, good & bad): pick = np.where(c.any(1)[:, None], c, pick)
        a = np.where(pick, rng.random((n, Q)), -1).argmax(1); order[:, k] = a; used[r, a] = True
    return order


def run(job):
    rho, a, rep = job; rng = np.random.default_rng(zlib.crc32(repr((CFG["seed"], rho, a, rep)).encode())); c = CFG["campaigns"]; draw = lambda al, n: (lambda b: (b, S.random_investigation(b, 4, 14, rng)))(S.simulate(S.SimConfig(rho=rho, alpha=al), n, CFG["alerts_per_campaign"], rng))
    T, C = draw(CFG["source_alpha"], c["train"]), draw(CFG["source_alpha"], c["calibration"]); F, _ = fit_all(Evidence.from_batch(*T), Evidence.from_batch(*C), clusters=T[0].campaign, rng=np.random.default_rng(rep), partition_alpha=CFG["source_alpha"]); b, _ = draw(a, c["test"]); n, Q = b.outcome.shape; O = R.oracle_model(S.SimConfig(rho=rho)); ta = adjacency(b.meta, "true", true_group=b.latent["group"]); rows = []
    for name, order in (("masking", masking_order(b, rng)), ("random", rng.random((n, Q)).argsort(1))):
        rank = np.empty_like(order); np.put_along_axis(rank, order, np.arange(Q)[None], 1); done, conf = {}, {}
        for d in range(4, 15):
            o = np.where(rank < d, b.outcome, -1); e = Evidence.from_batch(b, o); P = {m: F[m](e) for m in METHODS}; P["oracle"] = 1 / (1 + np.exp(-O.posterior_logit(o, component_labels(ta, e.p), b.tier))); mal = (o == MAL).any(1)
            for m, q in P.items(): z = done.setdefault(m, np.zeros(n, bool)); new = (q <= TAU) & (o == 1).any(1) & ~z; z |= new; k = conf.setdefault(m, np.zeros(n, bool)); k |= new & mal
        for m in done: rows += [{"rho": rho, "alpha": a, "replicate": rep, "investigator": name, "method": m, "subset": s, **row(np.zeros(n), z, b.y)} for s, z in (("all", done[m]), ("conflicting", conf[m]))]
    return rows


def jobs(): return [(r, a, k) for r in CFG["rho_grid"] for a in CFG["alphas"] for k in range(CFG["replicates"])]
def collect(res, out): pd.DataFrame([x for a in res for x in a]).to_csv(out / "exp10_replicates.csv", index=False)
