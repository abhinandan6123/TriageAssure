"""Experiments 11 to 15 of the AP-RDC stage. One module; criteria in configs/experiment11_15.json."""
import sys, json, pathlib, zlib, time, tracemalloc
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from scipy.special import expit, logit
from triage_assure import simulator as S, risk_model as R
from triage_assure.baselines import Evidence, _sk, fit_parameter_set, fit_component
from triage_assure.calibration import fit_platt
from triage_assure.certify import AuditCertificate, Certificate, block_phi, certified_bounds, compositions, crp_allowance, evidence_budget, exact_max, ledger, simultaneous_band
from triage_assure.connected_components import component_labels, composition, design
from triage_assure.provenance import adjacency
from triage_assure.robust import SetSolver, bracket_holds, robust_llr, robust_llr_set
import scenarios as X
from run_experiment5 import persistent_order
CFG = json.loads((ROOT / "configs/experiment11_15.json").read_text()); TAU, CAP, L = CFG["tau"], CFG["cap"], logit(CFG["tau"]); PER = CFG["alerts_per_campaign"]


def seeded(*k): return np.random.default_rng(zlib.crc32(repr((CFG["seed"],) + k).encode()))
def sim(rho, gen, a, n, rng): return S.simulate(S.SimConfig(rho=rho, generator=gen, alpha=a), n, PER, rng)
def look(b, rng): return S.random_investigation(b, *CFG["n_observations_range"], rng)
def cell(d, y): return {"n": len(d), "n_closed": int(d.sum()), "n_attack_closed": int(y[d].sum()), "false_dismissal": float(d[y == 1].mean()), "escalated": float(1 - d.mean())}


class Fit:
    """Training once per replicate: counts (M0), and the RCC parameters with their bootstrap refits."""
    def __init__(self, rho, gen, rng, refits=CFG["refits"], train=CFG["campaigns"]["train"]):
        b = sim(rho, gen, CFG["source_alpha"], train, rng); t = Evidence.from_batch(b, look(b, rng)); lab = component_labels(t.certain, t.p); self.base = fit_component(t.o, lab, t.y, t.tier); self.models = fit_parameter_set(t, b.campaign, self.base, rng, refits); self.pr = np.array([m.prior_logit for m in self.models])[:, None]; self.sol = SetSolver(self.models); self.g = _sk("lr", design(t.f, "M0"), t.y); self.memo = {}
    def all(self, e): return self.pr + robust_llr_set(self.models, e.o, e.certain, e.upper, self.sol)
    def coarse(self, e): return self.base.posterior_logit(np.where(e.o == 3, -1, e.o), component_labels(e.upper | e.certain, e.p), e.tier)
    def m0(self, e): return self.g(design(e.f, "M0"))


def decide(B, e, budget): ben = (e.o == 1).any(1); return ledger(B, ben, TAU, CAP)[0] if budget else (B <= L) & ben
def true_parts(b, e, O): return O.prior_logit + robust_llr(O, e.o, e.certain, e.upper), O.posterior_logit(e.o, component_labels(adjacency(b.meta, "true", true_group=b.latent["group"]), e.p), b.tier)


def exp11(rho, gen, rep):
    rng = seeded("e11", rho, gen, rep); F = Fit(rho, gen, rng); O = R.oracle_model(S.SimConfig(rho=rho, generator=gen)); rows = []
    for a in CFG["experiment11"]["alphas"]:
        b = sim(rho, gen, a, CFG["campaigns"]["test"], rng); e = Evidence.from_batch(b, look(b, rng)); V = F.all(e); tr, orc = true_parts(b, e, O); ok = bracket_holds(e.certain, e.upper, b.latent["group"], e.p); B = {"M0": F.m0(e), "COARSE": F.coarse(e), "RCC": V[0], "RCC+": V.max(0), "true": tr, "oracle": orc}
        for n, x in B.items():
            for bud in (0, 1): d = decide(x, e, bud); rows.append({"part": "level", "rho": rho, "generator": gen, "replicate": rep, "alpha": a, "method": ("AP-RDC" if n == "RCC+" else n + "+budget") if bud else n, **cell(d, e.y), "certified": float(expit(x[d]).sum()), "undominated": int((d & (orc > x + 1e-9)).sum()), "bracket_failed": int((d & ~ok).sum()), "dominated_all": float((x >= orc - 1e-9).mean())})
    if gen == "copy":
        a = CFG["experiment11"]["persistent_alpha"]; b = sim(rho, gen, a, CFG["campaigns"]["test"], rng); order = persistent_order(b, rng); rank = np.empty_like(order); np.put_along_axis(rank, order, np.arange(16)[None], 1); E = [Evidence.from_batch(b, np.where(rank < k, b.outcome, -1)) for k in range(4, 15)]; ben = np.stack([(e.o == 1).any(1) for e in E], 1); V = [F.all(e) for e in E]
        for n, x in {"RCC": np.stack([v[0] for v in V], 1), "RCC+": np.stack([v.max(0) for v in V], 1), "COARSE": np.stack([F.coarse(e) for e in E], 1), "M0": np.stack([F.m0(e) for e in E], 1)}.items():
            for bud in (0, 1): d = ledger(x, ben, TAU, CAP)[0] if bud else ((x <= L) & ben).any(1); rows.append({"part": "agent", "rho": rho, "generator": gen, "replicate": rep, "alpha": a, "method": ("AP-RDC" if n == "RCC+" else n + "+budget") if bud else n, **cell(d, b.y)})
    return rows


def exp11b(rho, train, rep):
    """Coverage of three parameter sets at the level that the training-conditional theorem needs: does the bound dominate the true-parameter bound for EVERY test alert?"""
    rng = seeded("e11b", rho, train, rep); F = Fit(rho, "copy", rng, CFG["experiment11b"]["refits"], train); O = R.oracle_model(S.SimConfig(rho=rho)); b = sim(rho, "copy", CFG["experiment11b"]["alpha"], CFG["campaigns"]["test"], rng); e = Evidence.from_batch(b, look(b, rng)); V = F.all(e); tr, _ = true_parts(b, e, O); band = simultaneous_band(F.models); near = V[0] <= L + .5; Z = V[:, near]; sd = Z[1:].std(0, ddof=1); c = np.quantile(((Z[0] - Z[1:]) / sd).max(1), .95); K = compositions(14)
    B = {"point estimate (RCC)": V[0], "maximum of 20 refits (RCC+)": V[:20].max(0), "decision-level band": V[0] + c * V[1:].std(0, ddof=1), "block-level band": Certificate(band=band).bound(e)}; rows = []
    for n, x in B.items():
        for bud in (0, 1): d = decide(x, e, bud); rows.append({"rho": rho, "train_campaigns": train, "replicate": rep, "set": n, "budget": bud, **cell(d, e.y), "alerts_dominated": float((x >= tr - 1e-9).mean()), "all_dominated": bool((x >= tr - 1e-9).all()), "closed_dominated": float((x >= tr - 1e-9)[d].mean()) if d.any() else np.nan})
    return rows


def exp12(rep):
    c = CFG["experiment12"]; rng = seeded("e12", rep); F = Fit(c["rho"], "copy", rng); O = R.oracle_model(S.SimConfig(rho=c["rho"])); rows = []
    for a in c["alphas"]:
        b0 = sim(c["rho"], "copy", a, CFG["campaigns"]["test"], rng); o = look(b0, rng)
        for s in X.PROVENANCE:
            b = X.corrupt(b0, s, rng); e = Evidence.from_batch(b, o); h = X.hardened(b, o); V = F.all(e); W = F.all(h); g = b.latent["group"]; M = {"RCC": (V[0], e, 0), "RCC+": (V.max(0), e, 0), "AP-RDC": (V.max(0), e, 1), "COARSE": (F.coarse(e), e, 0), "COARSE+budget": (F.coarse(e), e, 1), "AP-RDC, hardened bracket": (W.max(0), h, 1), "oracle": (true_parts(b, e, O)[1], e, 0)}
            for n, (x, ev, bud) in M.items(): d = decide(x, ev, bud); ok = bracket_holds(ev.certain, ev.upper, g, ev.p); rows.append({"scenario": s, "alpha": a, "replicate": rep, "method": n, **cell(d, e.y), "coverage": float(ok.mean()), "bracket_failed": int((d & ~ok).sum()), "attacks_closed_bracket_failed": int((d & ~ok & (e.y == 1)).sum())})
    return rows


def truth_model(k):
    """Block log-likelihood ratios of a shifted world (single dependence parameter) with the package's own parameterisation."""
    t = np.array([[.8, .2], [1 - k.get("theta1", .8), k.get("theta1", .8)]]); kap = np.sqrt(k.get("rho", .75)); C = np.stack([S.CHANNEL, np.stack([S.CHANNEL[0], np.array(k.get("channel1", S.CHANNEL[1]))])]); marg = np.einsum("yz,yzo->yo", t, C); W = kap * C + (1 - kap) * marg[:, None]; return R.LatentClassModel(np.log(np.repeat(W[:, :, None], 3, 2)), np.log(t), 0.)


def exp13(rep):
    c = CFG["experiment13"]; rng = seeded("e13", rep); F = Fit(c["rho"], "copy", rng); rows = []
    for s, k in X.SHIFT.items():
        b = X.generate(CFG["campaigns"]["test"], PER, rng, **{"alpha": (c["alpha"],) * 2, "rho": c["rho"], **k}); o = look(b, rng); e = Evidence.from_batch(b, o); V = F.all(e); B = {"M0": (F.m0(e), 0), "RCC": (V[0], 0), "COARSE+budget": (F.coarse(e), 1)}
        need = np.nan
        if "kappa_by_source" not in k:       # smallest delta with phi_true <= phi_model + 2 delta on every block of this test set, for the model that attains the maximum over the set
            lab = component_labels(adjacency(b.meta, "true", true_group=b.latent["group"]), e.p); K = np.unique(composition(lab, e.o)[..., :3].reshape(-1, 3), axis=0); K = K[K.sum(1) > 0]; need = max(0., float((block_phi(truth_model(k), K) - np.max([block_phi(m, K) for m in F.models], 0)).max() / 2))
        for dl in c["deltas"]: B[f"AP-RDC, delta {dl:g}"] = (V.max(0) if dl == 0 else Certificate(F.models, delta=dl).bound(e), 1)
        if s.startswith("S6"): gam, eta = crp_allowance(.5, 4., e.p.sum(1)); B["AP-RDC, threat allowance"] = (Certificate(F.models, gamma=gam, eta=eta).bound(e), 1)
        if s.startswith("S5"): B["AP-RDC, prior 0.5"] = (Certificate(F.models, prior_plus=.5).bound(e), 1)
        for n, (x, bud) in B.items():
            d = decide(x, e, bud); u = AuditCertificate(TAU); t = 0
            for v in e.y[d]:
                if u.update(int(v)): t = u.n; break
            rows.append({"scenario": s, "replicate": rep, "method": n, **cell(d, e.y), "delta_needed": need, "released_after": t})
    return rows


def exp14(n, rep):
    """One upper component with n observations: worst case for the solver (no lower links) and with lower blocks of two to four."""
    rng = np.random.default_rng([CFG["experiment14"]["seed"], n, rep]); m = R.oracle_model(S.SimConfig(rho=.75)); f = lambda k: block_phi(m, k); rows = []
    for kind in ("single observations", "blocks of 2 to 4"):
        for ev in ("mixed", "conflicting (5% malicious)"):
            p = (.3, .4, .3) if ev == "mixed" else (.05, .60, .35); size = np.ones(n, int) if kind[0] == "s" else rng.integers(2, 5, n); size = size[np.cumsum(size) <= n]; fine = [tuple(rng.multinomial(k, p)) for k in size]; r = {"observations": n, "kind": kind, "evidence": ev, "repeat": rep}; T = len(set(fine)); states = int(np.prod([fine.count(t) + 1 for t in set(fine)], dtype=object))
            if states <= 20_000: tracemalloc.start(); t0 = time.perf_counter(); v, _ = exact_max(fine, f); r.update(exact=v, exact_s=time.perf_counter() - t0, exact_mb=tracemalloc.get_traced_memory()[1] / 1e6); tracemalloc.stop()
            tracemalloc.start(); t0 = time.perf_counter(); lo, hi = certified_bounds(fine, f); r.update(states=float(states), types=T, lower=lo, upper=hi, bound_s=time.perf_counter() - t0, bound_mb=tracemalloc.get_traced_memory()[1] / 1e6); tracemalloc.stop(); rows.append(r)
    return rows


def exp15(env, split):
    """Real alerts. Is a model from other environments close enough to the target environment for the certificate to close anything? delta is estimated against a model fitted on half of the target's clusters; decisions are scored on the other half."""
    import run_experiment7 as X7
    D = {n: X7.build(n, np.random.default_rng(zlib.crc32(repr((X7.CFG["seed"], n)).encode())))["fit"] for n in X7.ENV}; rng = seeded("e15", env, split); own = D[env]; cl = sorted({x[3] for x in own}); att = {x[3] for x in own if x[2]}; half = set()
    for has in (True, False): g = [c for c in cl if (c in att) == has]; half |= set(rng.permutation(g)[: (len(g) + 1) // 2])
    if len(att) < 2: half = set(rng.permutation(cl)[: len(cl) // 2])
    def fit(L):
        t = X7.pack([x[:3] for x in L]); b = fit_component(t.o, component_labels(t.certain, t.p), t.y, t.tier); cid = np.unique([x[3] for x in L], return_inverse=True)[1]; return b, fit_parameter_set(t, cid, b, rng, CFG["refits"])
    tr = [x for x in own if x[3] in half]; te = [x for x in own if x[3] not in half]; e = X7.pack([x[:3] for x in te]); K = np.unique(composition(component_labels(e.upper | e.certain, e.p), e.o)[..., :3].reshape(-1, 3), axis=0); K = K[K.sum(1) > 0]; rows = []; two = len({x[2] for x in tr}) == 2
    for name, L in {"other environments": [x for n in X7.ENV if n != env for x in D[n]], "same environment": tr}.items():
        if len({x[2] for x in L}) < 2: continue
        b, P = fit(L); ref = fit(tr)[0] if two else None; need = max(0., float((block_phi(ref, K) - np.max([block_phi(m, K) for m in P], 0)).max() / 2)) if name[0] == "o" and two else np.nan; c = Certificate(P); B = c.bound(e); ben = (e.o == 1).any(1)
        for m, d in {"RCC": (Certificate([b]).bound(e) <= logit(TAU)) & ben, "RCC+": (B <= logit(TAU)) & ben, "AP-RDC": ledger(B, ben, TAU, CAP)[0]}.items(): rows.append({"environment": env, "split": split, "model_from": name, "method": m, **cell(d, e.y), "prevalence": float(e.y.mean()), "delta_needed": need, "evidence_budget": evidence_budget(b, max(1, int(K.sum(1).max()))), "largest_allowance": evidence_budget(b, max(1, int(K.sum(1).max()))) / 2})
    return rows


KIND = {"e11": exp11, "e11b": exp11b, "e12": exp12, "e13": exp13, "e14": exp14, "e15": exp15}
def run(job): return KIND[job[0]](*job[1:])
def jobs():
    c = CFG["experiment11"]; d = CFG["experiment11b"]; return [("e12", k) for k in range(CFG["experiment12"]["replicates"])] + [("e13", k) for k in range(CFG["experiment13"]["replicates"])] + [("e11", r, g, k) for r in c["rho"] for g in c["generators"] for k in range(c["replicates"])] + [("e11b", r, t, k) for r, t in d["cells"] for k in range(d["replicates"])] + [("e15", n, k) for n in CFG["experiment15"]["environments"] for k in range(CFG["experiment15"]["splits"])]
def collect(res, out):
    J = jobs()
    for k, f in (("e11", "exp11_replicates"), ("e11b", "exp11b_coverage"), ("e12", "exp12_provenance"), ("e13", "exp13_shift"), ("e15", "exp15_real_transfer")): pd.DataFrame([x for j, a in zip(J, res) if j[0] == k for x in a]).to_csv(out / f"{f}.csv", index=False)


if __name__ == "__main__": c = CFG["experiment14"]; pd.DataFrame([x for n in c["sizes"] for k in range(c["repeats"]) for x in exp14(n, k)]).to_csv(ROOT / "results/metrics/exp14_scaling.csv", index=False)      # timed alone, one process
