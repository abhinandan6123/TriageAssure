"""Common scoring interface for all closure methods. Each method is fitted on training campaigns and calibrated on separate ones."""
from __future__ import annotations
import numpy as np
from scipy.special import logit
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from .calibration import apply_platt, fit_platt
from .connected_components import component_labels, composition, design, features
from .evidence import BEN, EMP, ERR, MAL
from .provenance import adjacency
from .risk_model import design_effect, fit_aggregate_discount, fit_blind, fit_component
from .robust import SetSolver, averaged_llr, robust_llr_set


class Evidence:
    """One evidence set with its three declared graphs: best estimate, certain links, all links not excluded."""
    def __init__(self, obs, y, source, tier, best, certain, upper):
        self.o, self.y, self.src, self.tier, self.p = obs, y, source, tier, obs >= 0; self.best, self.certain, self.upper = best, certain, upper
        self.lab = component_labels(best, self.p); self.f = features(obs, best, self.lab, source)

    @classmethod
    def from_batch(cls, b, obs, iou=.25):
        p = obs >= 0; A = lambda k: adjacency(b.meta, k, iou, id_known=p); return cls(obs, b.y, b.meta.source, b.tier, A("id_first"), A("id_only"), A("wide"))


def one_per_component(e):
    """Effective-source counting: each component votes once (malicious over benign over empty over error)."""
    k = composition(e.lab, e.o) > 0; v = np.where(k[..., MAL], MAL, np.where(k[..., BEN], BEN, np.where(k[..., EMP], EMP, np.where(k[..., ERR], ERR, -1))))
    return np.stack([(v == o).sum(1) for o in range(4)], 1).astype(float)


def certain_pairs(e):
    q = e.o.shape[1]; i, j = np.triu_indices(q, 1); return int((e.certain & e.p[:, :, None] & e.p[:, None])[:, i, j].sum())


def _sk(kind, X, y):
    m = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000)) if kind == "lr" else HistGradientBoostingClassifier(max_iter=80, learning_rate=.06, max_leaf_nodes=8, min_samples_leaf=40, random_state=0)
    m.fit(X, y); return lambda Z: logit(np.clip(m.predict_proba(Z)[:, 1], 1e-9, 1 - 1e-9))


def fit_rcc(tr, ca, m4, min_pairs=50):
    """RCC parameters and recalibration. kappa comes from certain links only (from m4 when they are too few).
    The Platt map is fitted on the scores of the SAME parameters under the best-estimate graph, not on the worst-case scores,
    so recalibration corrects the likelihood without learning away the caution of the maximum."""
    n = certain_pairs(tr); mr = fit_component(tr.o, component_labels(tr.certain, tr.p), tr.y, tr.tier) if n >= min_pairs else m4
    return mr, fit_platt(mr.posterior_logit(ca.o, ca.lab, ca.tier), ca.y), n


def fit_parameter_set(tr, clusters, base, rng, size=19, groups=None):
    """The fitted model, `size` refits on bootstrap samples of whole training clusters (campaigns), and one fit per training
    group (organisation) where groups are given, so that the set also spans differences between organisations."""
    lab = component_labels(tr.certain, tr.p); names, code = np.unique(clusters, return_inverse=True); out = [base]
    for _ in range(size):
        w = np.bincount(rng.integers(0, len(names), len(names)), minlength=len(names))[code]
        if len(np.unique(tr.y[w > 0])) == 2: out.append(fit_component(tr.o, lab, tr.y, tr.tier, w, base.info.get("coordinates")))
    for g in ([] if groups is None else np.unique(groups)):
        w = (np.asarray(groups) == g).astype(float)
        if len(np.unique(tr.y[w > 0])) == 2: out.append(fit_component(tr.o, lab, tr.y, tr.tier, w, base.info.get("coordinates")))
    return out


def doubly_robust_logit(models, e, solver=None):
    """Largest attack log-odds over every admissible grouping AND every parameter vector in the set."""
    return (np.array([m.prior_logit for m in models])[:, None] + robust_llr_set(models, e.o, e.certain, e.upper, solver)).max(0)


def effective_threshold(platt, tau):
    """Closing at the recalibrated threshold tau equals closing at this threshold on the uncalibrated bound."""
    a, b = platt; return float(1 / (1 + np.exp(-(logit(tau) - a) / b)))


def fit_all(tr, ca, mixed=None, min_pairs=50, crc_risk=.01, clusters=None, rng=None, set_size=19, partition_alpha=None, groups=None):
    """name -> function(Evidence) returning attack probabilities. mixed = (train, calibration) at several redundancy levels.
    RCC uses no recalibration; RCC-cal is recalibrated; RCC+ (needs clusters and rng) is also robust to parameter uncertainty."""
    out, info = {}, {}
    def add(name, score, cal=ca):
        pl = fit_platt(score(cal), cal.y); out[name] = lambda e, s=score, p=pl: apply_platt(p, s(e)); return pl
    for name, kind, fs in (("M0", "lr", "M0"), ("M2", "lr", "M2"), ("GBM", "gbm", "M3")): g = _sk(kind, design(tr.f, fs), tr.y); add(name, lambda e, g=g, fs=fs: g(design(e.f, fs)))
    g = _sk("lr", one_per_component(tr), tr.y); add("DEDUP", lambda e, g=g: g(one_per_component(e)))
    bl = fit_blind(tr.o, tr.y, tr.tier); alone = lambda e: np.where(e.p, np.arange(e.o.shape[1])[None], -1); L = lambda e: bl.llr(e.o, alone(e), e.tier); r = fit_aggregate_discount(L(tr), design_effect(tr.best, tr.p), tr.y, bl.prior_logit); info["kish_r"] = r
    add("KISH", lambda e: bl.prior_logit + L(e) / (1 + r * design_effect(e.best, e.p)))
    if mixed:
        for name, fs in (("AUG-M0", "M0"), ("AUG-M2", "M2")): g = _sk("lr", design(mixed[0].f, fs), mixed[0].y); add(name, lambda e, g=g, fs=fs: g(design(e.f, fs)), mixed[1])
    m4 = fit_component(tr.o, tr.lab, tr.y, tr.tier); add("M4", lambda e: m4.posterior_logit(e.o, e.lab, e.tier)); info["rho_all_links"] = m4.info["rho_hat"]
    mr, pl, n = fit_rcc(tr, ca, m4, min_pairs); info["certain_pairs"] = n; info["rho_certain"] = mr.info["rho_hat"]
    out["M4c"] = lambda e: apply_platt(pl, mr.posterior_logit(e.o, e.lab, e.tier)); raw = (0., 1.); one = SetSolver([mr]); bound = lambda e: mr.prior_logit + robust_llr_set([mr], e.o, e.certain, e.upper, one)[0]; out["RCC"] = lambda e: apply_platt(raw, bound(e)); out["RCC-cal"] = lambda e: apply_platt(pl, bound(e))
    err = lambda e: np.where(e.o == ERR, -1, e.o); out["COARSE"] = lambda e: apply_platt(raw, mr.posterior_logit(err(e), component_labels(e.upper | e.certain, e.p), e.tier)); info["_rcc"] = (mr, pl)      # every link that is not excluded is taken as real
    if partition_alpha: memo = {}; out["AVERAGE"] = lambda e: apply_platt(raw, mr.prior_logit + averaged_llr(mr, e.o, e.certain, e.upper, partition_alpha, memo))
    if clusters is not None: S = fit_parameter_set(tr, clusters, mr, rng, set_size, groups); info["rho_set_min"], info["rho_set_max"] = (f(m.info["rho_hat"] for m in S) for f in (min, max)); many = SetSolver(S); out["RCC+"] = lambda e: apply_platt(raw, doubly_robust_logit(S, e, many))
    # Conformal risk control on M0: largest threshold whose corrected calibration loss (attack AND closed) stays below the target
    q = out["M0"](ca); ben = (ca.o == BEN).any(1); t = np.unique(np.r_[0, q]); loss = np.array([((q <= x) & ben & (ca.y == 1)).sum() for x in t]); ok = (loss + 1) / (len(q) + 1) <= crc_risk; info["crc_tau"] = float(t[ok].max()) if ok.any() else -1.0
    return out, info
