"""Experiments 18 to 22: calibrated parameter region, certified maximum, certificate violations. Criteria in configs/experiment18_22.json.
  python experiments/run_experiment18.py            Experiment 22 only (optimiser, timed alone in one process); the others run through run_all.py"""
import sys, json, pathlib, zlib, time, tracemalloc
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "experiments")]
from scipy.special import expit, logit
from triage_assure import region as G, risk_model as R, simulator as S
from triage_assure.baselines import Evidence, _sk, fit_component, fit_parameter_set
from triage_assure.certify import Certificate, block_phi, compositions, exact_max, ledger
from triage_assure.connected_components import component_labels, composition, design
from triage_assure.provenance import adjacency
from triage_assure.robust import robust_llr, upper_blocks
from triage_assure.selection_adjusted import fit_selection_adjusted
import run_experiment11 as X11, scenarios as X
CFG = json.loads((ROOT / "configs/experiment18_22.json").read_text()); TAU, CAP, PER, L = CFG["tau"], CFG["cap"], CFG["alerts_per_campaign"], logit(CFG["tau"])


def seeded(*k): return np.random.default_rng(zlib.crc32(repr((CFG["seed"],) + k).encode()))
def look(b, rng): return S.random_investigation(b, *CFG["n_observations_range"], rng)


# ---------------------------------------------------------------- worlds with a known true posterior
def mixture_world(n, rng, alpha, kappas=(1., np.sqrt(.5))):
    """Two kinds of activity, with strong and weaker copying, in equal shares. The fitted model has one kind. Same marginals, same average pair correlation."""
    s = int(rng.integers(2 ** 31)); a, b = (X.generate(n, PER, np.random.default_rng(s), alpha=(alpha,) * 2, rho=k ** 2) for k in kappas); g = a.latent["group"]; kind = np.take_along_axis(rng.random(g.shape) < .5, g, 1); o = np.where(kind, a.outcome, b.outcome); eid = np.where(kind, a.meta.event_id, b.meta.event_id); a.outcome, a.meta.event_id = o, eid; return a


def density(m, k):
    """log P(block | y) for compositions k: (2, K)."""
    return np.logaddexp.reduce(np.einsum("ko,yzo->kyz", k.astype(float), m.logW[:, :, 0, :3]) + m.logPz, axis=2).T


def bounded_world(delta):
    """The shift towards benign-looking attacks, scaled so that the largest error of log P(block | y) over all blocks of up to 14 results equals delta."""
    k = compositions(14); d0 = density(X11.truth_model({"rho": .75}), k); at = lambda t: dict(theta1=.8 - .1 * t, channel1=tuple((1 - t) * np.array(S.CHANNEL[1]) + t * np.array([.55, .25, .15, .05]))); err = lambda t: np.abs(density(X11.truth_model({"rho": .75, **at(t)}), k) - d0).max(); lo, hi = 0., 1.
    for _ in range(50): m = (lo + hi) / 2; lo, hi = (m, hi) if err(m) <= delta else (lo, m)
    return at(lo), float(err(lo))


def true_model(world, rho=.75):
    if world == "copula": return R.oracle_model(S.SimConfig(rho=rho, generator="copula"))
    if world == "mixture": a, b = (X11.truth_model({"rho": r}) for r in (1. - 1e-12, .5)); return R.LatentClassModel(np.concatenate([a.logW, b.logW], 1), np.concatenate([a.logPz, b.logPz], 1) - np.log(2), 0.)
    return X11.truth_model({"rho": rho, **(world if isinstance(world, dict) else {})})


def true_logit(b, e, m, prior, alphas=None):
    """P*(Y=1 | evidence, true grouping): the quantity that a certificate must not fall below."""
    lab = component_labels(adjacency(b.meta, "true", true_group=b.latent["group"]), e.p); v = logit(prior) + m.llr(np.where(e.o == 3, -1, e.o), np.where(e.o == 3, -1, lab), e.tier)
    if alphas is not None: a0, a1 = alphas; n = e.p.sum(1); c = np.r_[0, np.cumsum([np.log((a0 + j) / (a1 + j)) for j in range(20)])]; H = np.array([len(set(r[r >= 0])) for r in lab]); v = v + H * np.log(a1 / a0) + c[n]
    return v


def world(name, n, rng, bounded=None):
    """(batch, true model, prior, CRP concentrations if they depend on the threat)."""
    g = lambda **k: X.generate(n, PER, rng, **{"alpha": (1., 1.), "rho": .75, **k}); T = lambda k, p=.3, a=None: (true_model({q: v for q, v in k.items() if q in ("theta1", "channel1")}), p, a)
    if name.startswith("matched"): a = float(name.split()[-1]); return (g(alpha=(a, a)), *T({}))
    if name == "bounded likelihood error": return (g(**bounded), *T(bounded))
    if name == "channel shift": k = dict(channel1=(.55, .25, .15, .05)); return (g(**k), *T(k))
    if name == "stealthier attacks": return (g(theta1=.7), *T(dict(theta1=.7)))
    if name == "decoys": return (g(theta1=.56), *T(dict(theta1=.56)))
    if name == "prevalence 0.5": return (g(beta=(5, 5)), *T({}, .5))
    if name == "attacks more diverse": return (g(alpha=(.5, 4.)), *T({}, .3, (.5, 4.)))
    if name.startswith("prevalence"): p = float(name.split()[1]); return (g(beta=(10 * p, 10 * (1 - p))), *T({}, p))
    if name == "copula": return (S.simulate(S.SimConfig(rho=.75, generator="copula", alpha=1.), n, PER, rng), true_model("copula"), .3, None)
    if name == "mixture": return (mixture_world(n, rng, 1.), true_model("mixture"), .3, None)
    raise ValueError(name)


def training_batch(name, n, rho, rng):
    a = CFG["source_alpha"]
    if name == "copula": return S.simulate(S.SimConfig(rho=rho, generator="copula", alpha=a), n, PER, rng)
    if name == "mixture": return mixture_world(n, rng, a)
    if name.startswith("prevalence"): p = float(name.split()[1]); return X.generate(n, PER, rng, alpha=(a, a), rho=rho, beta=(10 * p, 10 * (1 - p)))
    return S.simulate(S.SimConfig(rho=rho, alpha=a), n, PER, rng)


# ---------------------------------------------------------------- training once, scoring many worlds
class Fit:
    def __init__(self, b, rng, adjusted=False):
        e = Evidence.from_batch(b, look(b, rng)); lab = component_labels(e.certain, e.p); s = rng.integers(2 ** 31); self.base = fit_component(e.o, lab, e.y, e.tier); self.models = fit_parameter_set(e, b.campaign, self.base, np.random.default_rng(s), CFG["refits"]); self.region = G.fit_region(e.o, lab, e.y, b.campaign, np.random.default_rng(s + 1), 1 - CFG["level"]); self.m0 = _sk("lr", design(e.f, "M0"), e.y)
        self.sets = {"RCC": Certificate([self.base]), "RCC+": Certificate(self.models), "REGION": G.ContinuousCertificate(self.region, eps=CFG["eps"])}
        if adjusted:
            r = np.random.default_rng(s); _, code = np.unique(b.campaign, return_inverse=True); C = code.max() + 1; a = [fit_selection_adjusted(e.o, lab, e.y)]
            for _ in range(CFG["refits"]): a.append(fit_selection_adjusted(e.o, lab, e.y, np.bincount(r.integers(0, C, C), minlength=C)[code], a[0].info["coordinates"]))
            self.sets["RCC+ adjusted"] = Certificate(a)


def score(F, b, e, truth, extra, tags):
    """One row per method: closures, attacks closed, certificate violations. `worst` is the bound with the true parameters and the same bracket."""
    ben = (e.o == 1).any(1); err = np.where(e.o == 3, -1, e.o); B = {k: c.bound(e) for k, c in F.sets.items()}; B["All links"] = F.base.posterior_logit(err, component_labels(e.upper | e.certain, e.p), e.tier); B["Best-estimate graph"] = F.base.posterior_logit(err, e.lab, e.tier); B["Counts (M0)"] = F.m0(design(e.f, "M0")); B["Oracle"] = truth; B.update(extra); rows = []
    for n, x in B.items():
        for bud in (0, 1):
            if bud and n not in ("RCC+", "REGION", "RCC+ adjusted"): continue
            d = ledger(x, ben, TAU, CAP)[0] if bud else (x <= L) & ben; low = x < truth - 1e-9; rows.append({**tags, "method": {"RCC+": "AP-RDC", "REGION": "REGION + budget", "RCC+ adjusted": "AP-RDC adjusted"}[n] if bud else n, "n": len(d), "n_attack": int(e.y.sum()), "n_closed": int(d.sum()), "n_attack_closed": int(e.y[d].sum()), "violations": int(low.sum()), "violations_closed": int((low & d).sum()), "true_risk_closed": float(expit(truth[d]).sum()), "certified_risk_closed": float(expit(x[d]).sum()), **({} if bud else {f"c{t}": int(((x <= logit(t)) & ben).sum()) for t in CFG["taus"]} | {f"a{t}": int(e.y[(x <= logit(t)) & ben].sum()) for t in CFG["taus"]})})
            if n in ("Counts (M0)", "Best-estimate graph", "Oracle"): q = np.clip(expit(x), 1e-6, 1 - 1e-6); o = np.array_split(np.argsort(q, kind="stable"), 10); rows[-1].update(brier=float(((q - e.y) ** 2).mean()), log_loss=float(-(e.y * np.log(q) + (1 - e.y) * np.log(1 - q)).mean()), ece=float(sum(len(i) * abs(q[i].mean() - e.y[i].mean()) for i in o) / len(q)))
    return rows


def region_tags(r, x0, prior): return {"region": r is not None, "covered": bool(r is not None and r.contains(x0, logit(prior))), "fit_p": np.nan if r is None else r.info["fit_p"], "cells": 0 if r is None else r.info["cells"]}


def e18(world_name, n, rho, batch):
    out = []
    for k in range(batch * CFG["e18_coverage"]["batch"], (batch + 1) * CFG["e18_coverage"]["batch"]):
        rng = seeded("e18", world_name, n, rho, k); b = training_batch(world_name, n, rho, rng); e = Evidence.from_batch(b, look(b, rng)); lab = component_labels(e.certain, e.p); r = G.fit_region(e.o, lab, e.y, b.campaign, rng, 1 - CFG["level"]); x = G.from_model(R.oracle_model(S.SimConfig(rho=rho))); row = {"world": world_name, "campaigns": n, "rho": rho, "replicate": k, **region_tags(r, x, .3)}
        if r is not None: row.update(cover_dependence=bool(((x[:3] >= r.lo[:, :3] - 1e-12) & (x[:3] <= r.hi[:, :3] + 1e-12)).all(1).any()), cover_marginals=bool(((x[3:] >= r.lo[0, 3:]) & (x[3:] <= r.hi[0, 3:])).all()), cover_prior=bool(logit(.3) <= r.prior_logit), volume=float(np.prod(r.hi[:, :3] - r.lo[:, :3], 1).sum()), marginal_width=float(np.log(r.hi[0, 3:] / r.lo[0, 3:]).mean()), prior_upper=float(expit(r.prior_logit)))
        out.append(row)
    return out


def e19(n, rep):
    c = CFG["e19_training_size"]; rng = seeded("e19", n, rep); F = Fit(training_batch("copy", n, c["rho"], rng), rng, True); b, m, p, _ = world(f"matched, alpha {c['alpha']:g}", c["test_campaigns"], rng); e = Evidence.from_batch(b, look(b, rng)); t = time.perf_counter(); F.sets["REGION"].bound(e); t = time.perf_counter() - t; tr = true_logit(b, e, m, p); O = R.oracle_model(S.SimConfig(rho=c["rho"])); worst = O.prior_logit + robust_llr(O, e.o, e.certain, e.upper); x = G.from_model(O); log = F.sets["REGION"].log; tags = {"campaigns": n, "replicate": rep, **region_tags(F.region, x, p), "seconds": t, "solved": len(log), "node_limit": sum(q[3] == "budget" for q in log)}; rows = score(F, b, e, tr, {"True parameters": worst}, tags)
    for name in ("RCC", "RCC+", "REGION", "RCC+ adjusted"): v = F.sets[name].bound(e); f = np.isfinite(v); r = next(q for q in rows if q["method"] == name); r.update(all_dominated=bool((v >= worst - 1e-9).all()), inflation=float((v - worst)[f & (worst <= logit(CAP))].mean()) if (f & (worst <= logit(CAP))).any() else np.nan)
    return rows


def e20(kind, rep):
    c = CFG["e20_worlds"]; rng = seeded("e20", kind, rep); out = []; k, size = bounded_world(c["bounded_delta"]); F = Fit(training_batch("copy" if kind == "shared" else kind, c["campaigns"], c["rho"], rng), rng); x = G.from_model(R.oracle_model(S.SimConfig(rho=c["rho"]))); dl = c["bounded_delta"]
    if kind == "shared" and F.region is not None: allow = {"RCC, allowance": Certificate([F.base], delta=dl), "REGION, allowance": G.ContinuousCertificate(F.region, delta=dl, eps=CFG["eps"])}
    for w in (["matched, alpha 8", "matched, alpha 1", "matched, alpha 0.25", "bounded likelihood error", "channel shift", "stealthier attacks", "decoys", "prevalence 0.5", "attacks more diverse"] if kind == "shared" else [kind]):
        b, m, p, al = world(w, c["test_campaigns"], rng, k); e = Evidence.from_batch(b, look(b, rng)); extra = {}
        if kind == "shared" and w in c["delta_worlds"]: extra = {n: q.bound(e) for n, q in allow.items()}; extra["REGION, allowance and prior"] = extra["REGION, allowance"] - F.region.prior_logit + max(logit(.5), F.region.prior_logit)
        lab = component_labels(adjacency(b.meta, "true", true_group=b.latent["group"]), e.p); K = composition(lab, e.o)[..., :3].reshape(-1, 3); K = K[K.sum(1) > 0]; d = np.abs(density(m, K) - density(F.base, K)).max(0); d0 = np.abs(density(m, K) - density(true_model({}), K)).max(0)
        out += score(F, b, e, true_logit(b, e, m, p, al), extra, {"training": kind, "world": w, "replicate": rep, **region_tags(F.region, x, .3 if not kind.startswith("prevalence") else p), "envelope_blocks": len(K), **{f"outside_{t}": int((d > t).sum()) for t in (.1, .2, .3)}, "outside_declared_true": int((d0 > dl + 1e-9).sum()), "bounded_size": size})
    return out


def e21(env, split):
    """Real alerts. Test clusters (host and hour) never occur in training; every estimate comes from training clusters only."""
    import run_experiment7 as X7
    D = {n: X7.build(n, np.random.default_rng(zlib.crc32(repr((X7.CFG["seed"], n)).encode())))["fit"] for n in X7.ENV}; rng = seeded("e21", env, split); own = D[env]; cl = sorted({x[3] for x in own}); att = {x[3] for x in own if x[2]}; half = set()
    for has in (True, False): g = [c for c in cl if (c in att) == has]; half |= set(rng.permutation(g)[: (len(g) + 1) // 2])
    tr, te = [x for x in own if x[3] in half], [x for x in own if x[3] not in half]; assert not {x[3] for x in tr} & {x[3] for x in te}; e = X7.pack([x[:3] for x in te]); ben = (e.o == 1).any(1); rows = []
    for name, Q in {"other environments": [x for n in X7.ENV if n != env for x in D[n]], "same environment": tr}.items():
        if len({x[2] for x in Q}) < 2: rows.append({"environment": env, "split": split, "model_from": name, "method": "REGION", "state": "one class only"}); continue
        t = X7.pack([x[:3] for x in Q]); cid = np.unique([x[3] for x in Q], return_inverse=True)[1]; lab = component_labels(t.certain, t.p); r = G.fit_region(t.o, lab, t.y, cid, rng, 1 - CFG["level"]); base = fit_component(t.o, lab, t.y, t.tier); P = fit_parameter_set(t, cid, base, rng, CFG["refits"]); B = {"RCC": Certificate([base]).bound(e), "RCC+": Certificate(P).bound(e), "REGION": G.ContinuousCertificate(r, eps=CFG["eps"]).bound(e)}; pairs = G.linked_counts(t.o, lab, t.y, cid)[0][:, :, :3].sum((0, 2))
        for m, v in B.items():
            s = G.decision(v, ben, r); d = (v <= L) & ben; rows.append({"environment": env, "split": split, "model_from": name, "method": m, "state": "no region" if r is None else "model rejected" if r.info["fit_p"] < .01 else "valid", "fit_p": np.nan if r is None else r.info["fit_p"], "clusters": int(cid.max() + 1), "benign_pairs": pairs[0], "attack_pairs": pairs[1], "n": len(d), "n_attack": int(e.y.sum()), "n_closed": int(d.sum()), "n_attack_closed": int(e.y[d].sum()), "certified_close": int((s == G.CERTIFIED_CLOSE).sum()) if m == "REGION" else np.nan})
    return rows


def e22():
    """Optimiser alone: validity against sampled and locally optimised values, gap, and cost. One process."""
    c = CFG["e22_optimiser"]; rows = []; rng = seeded("e22"); b = training_batch("copy", 250, .75, rng); e = Evidence.from_batch(b, look(b, rng)); lab = component_labels(e.certain, e.p); r = G.fit_region(e.o, lab, e.y, b.campaign, rng); m = R.oracle_model(S.SimConfig(rho=.75)); P = [G.from_model(q) for q in fit_parameter_set(e, b.campaign, fit_component(e.o, lab, e.y, e.tier), rng, 19)]
    value = lambda pt, parts: r.prior_logit + sum(np.asarray(exact_max(p, lambda k: G.block_evidence(pt, k), 10 ** 6)[0]) for p in parts)
    for n in c["observations"]:
        for i in range(c["repeats"]):
            for ev, pr in (("mostly benign", (.03, .67, .30)), ("conflicting", (.12, .55, .33))):
                k = rng.multinomial(1, pr, n); cut = np.sort(rng.integers(0, n, min(3, n // 4 + 1))); parts = [tuple(sorted(map(tuple, q.tolist()))) for q in np.split(k, np.unique(cut)) if len(q)]; top = -np.inf
                for _ in range(4): top = max(top, float(value(r.sample(rng, 5000), parts).max()))
                x = r.sample(rng, 2000); j = int(np.argmax(value(x, parts))); y = x[j]; box = int(np.flatnonzero(((y >= r.lo) & (y <= r.hi)).all(1))[0]); step = (r.hi[box] - r.lo[box]) / 4
                for _ in range(60): z = np.clip(y + step * rng.standard_normal((200, 9)), r.lo[box], r.hi[box]); v = value(z, parts); q = int(np.argmax(v)); y, step = (z[q], step) if v[q] > value(y[None], parts)[0] else (y, step / 1.5)
                top = max(top, float(value(y[None], parts)[0])); finite = max(float(value(p[None], parts)[0]) for p in P)
                for eps in c["eps"]:
                    tracemalloc.start(); t = time.perf_counter(); a = G.maximise(r, parts, eps, max_nodes=c["max_nodes"]); t = time.perf_counter() - t; mb = tracemalloc.get_traced_memory()[1] / 1e6; tracemalloc.stop(); rows.append({"observations": n, "evidence": ev, "repeat": i, "eps": eps, "upper": a.upper, "lower": a.lower, "best_found": top, "finite_set": finite, "gap": a.upper - a.lower, "nodes": a.nodes, "status": a.status, "seconds": t, "mb": mb, "invalid": bool(a.upper < top - 1e-9)})
    return rows


KIND = {"e18": e18, "e19": e19, "e20": e20, "e21": e21}
def run(job): return KIND[job[0]](*job[1:])
def jobs():
    c = CFG["e18_coverage"]; J = []; B = c["replicates"] // c["batch"]
    J += [("e21", n, k) for n in CFG["e21_real"]["environments"] for k in range(CFG["e21_real"]["splits"])] + [("e20", w, k) for k in range(CFG["e20_worlds"]["replicates"]) for w in ["shared"] + CFG["e20_worlds"]["own_training"]]
    J += [("e19", n, k) for k in range(CFG["e19_training_size"]["replicates"]) for n in CFG["e19_training_size"]["campaigns"]] + [("e18", "copy", n, r, k) for n in c["campaigns"] for r in c["rho"] for k in range(B)] + [("e18", w, n, .75, k) for w in c["other_worlds"] for n in c["other_campaigns"] for k in range(B)]; return J
def collect(res, out):
    J = jobs()
    for k, f in (("e18", "exp18_coverage"), ("e19", "exp19_training_size"), ("e20", "exp20_worlds"), ("e21", "exp21_real")): pd.DataFrame([x for j, a in zip(J, res) if j[0] == k for x in a]).to_csv(out / f"{f}.csv", index=False)


if __name__ == "__main__": pd.DataFrame(e22()).to_csv(ROOT / "results/metrics/exp22_optimiser.csv", index=False)
