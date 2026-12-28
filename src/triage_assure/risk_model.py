"""Risk models.

LatentClassModel is the common engine: observations in one component share a
latent class z, and components are independent given Y:
    P(E | Y, G) = prod_c sum_z P(z | Y) prod_{i in c} W[Y, z, tier_i, o_i].
Blind naive Bayes is the special case with one class, or equivalently no edges.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit, logsumexp
from scipy.stats import norm
from . import simulator as S
from .connected_components import one_hot


@dataclass
class LatentClassModel:
    logW: np.ndarray        # (Y=2, Z, tier, outcome)
    logPz: np.ndarray       # (Y=2, Z)
    prior_logit: float
    info: dict | None = None

    def component_terms(self, obs, labels, tier):
        """logS (n, Y, Z, c): summed log-likelihood per class; phi (n, Y, c): marginal."""
        present = obs >= 0
        lw = self.logW[:, :, tier[None], np.maximum(obs, 0)] * present     # Y Z n q
        logS = np.einsum("yznq,nqc->nyzc", lw, one_hot(labels).astype(float))
        return logS, logsumexp(logS + self.logPz[None, :, :, None], axis=2)

    def llr(self, obs, labels, tier):
        _, phi = self.component_terms(obs, labels, tier)
        t = phi.sum(-1); return t[:, 1] - t[:, 0]

    def posterior_logit(self, obs, labels, tier):
        return self.prior_logit + self.llr(obs, labels, tier)


def oracle_model(cfg: S.SimConfig, nodes: int = 40) -> LatentClassModel:
    """True parameters. Combine with policy 'true' only; never available to a deployed policy."""
    R = S.tier_channel()
    if cfg.generator == "copy":
        k = np.sqrt(cfg.rho); marg = np.einsum("yz,tzo->yto", S.THETA, R)
        W = np.stack([[k * R[:, z] + (1 - k) * marg[y] for z in (0, 1)] for y in (0, 1)])
        pz = S.THETA
    else:
        r = min(S.tetrachoric(cfg.rho), 1 - 1e-9)
        x, w = np.polynomial.hermite_e.hermegauss(nodes)
        W = np.zeros((2, nodes, 3, 4))
        for y in (0, 1):
            p = norm.cdf((norm.ppf(S.THETA[y, 1]) - np.sqrt(r) * x) / np.sqrt(1 - r))
            W[y] = p[:, None, None] * R[None, :, 1] + (1 - p)[:, None, None] * R[None, :, 0]
        pz = np.tile(w / w.sum(), (2, 1))
    return LatentClassModel(np.log(W), np.log(pz), float(logit(S.PRIOR)))


def outcome_table(obs, y, tier) -> np.ndarray:
    """P(o | Y, tier), add-one smoothed."""
    p = np.ones((2, 3, 4)); t = np.broadcast_to(tier, obs.shape); yy = np.broadcast_to(y[:, None], obs.shape)
    m = obs >= 0
    np.add.at(p, (yy[m], t[m], obs[m]), 1)
    return p / p.sum(-1, keepdims=True)


def fit_blind(obs, y, tier) -> LatentClassModel:
    return LatentClassModel(np.log(outcome_table(obs, y, tier))[:, None], np.zeros((2, 1)), float(logit(y.mean())))


RIDGE = 0.01             # total penalty weight. Divided by n below, so its effect vanishes as data grow and the estimator is consistent.


def fit_component(obs, labels, y, tier, weights=None, start=None, ridge=RIDGE) -> LatentClassModel:
    """Penalised maximum likelihood on training campaigns. Generic start; no simulator value is read.
    weights (one per alert) are the multiplicities of a bootstrap sample."""
    wt = np.ones(len(y)) if weights is None else np.asarray(weights, float); n = wt.sum()
    h = one_hot(labels); cell = np.where(obs >= 0, tier[None] * 4 + obs, -1)
    K = np.einsum("nqc,nqk->nck", h.astype(np.int16), (cell[:, :, None] == np.arange(12)).astype(np.int16))
    yy = np.repeat(y, K.shape[1]); K = K.reshape(-1, 12); keep = K.sum(1) > 0
    U, inv = np.unique(np.column_stack([yy[keep], K[keep]]), axis=0, return_inverse=True); w = np.bincount(inv.ravel(), np.repeat(wt, h.shape[2])[keep])
    parts = [(U[U[:, 0] == v, 1:].astype(float), w[U[:, 0] == v]) for v in (0, 1)]
    many = len(np.unique(tier)) > 1

    def unpack(t):
        th = expit(t[:2]); kap = expit(t[2])
        T = np.concatenate([t[3:9].reshape(2, 3), np.zeros((2, 1))], 1); T = np.exp(T - logsumexp(T, axis=1, keepdims=True))
        f = np.array([1.0, expit(t[9]), expit(t[10])]) if many else np.ones(3)
        R = f[:, None, None] * T[None] + (1 - f)[:, None, None] * T.mean(0)
        Pz = np.array([[1 - th[0], th[0]], [1 - th[1], th[1]]])
        marg = np.einsum("yz,tzo->yto", Pz, R)
        W = kap * R.transpose(1, 0, 2)[None] + (1 - kap) * marg[:, None]
        return np.log(W), np.log(Pz), kap, th, T, f

    def nll(t):
        lW, lP, *_ = unpack(t)
        s = 0.0
        for v, (k, c) in enumerate(parts):
            s -= (c * logsumexp(k @ lW[v].reshape(2, 12).T + lP[v], axis=1)).sum()
        return (s + ridge * (t ** 2).sum()) / n

    t0 = np.array([-1.0, 1.0, 0.0, 0.5, 1.5, 1.0, 2.0, 0.0, 0.5, 0.5, -0.5])
    r = minimize(nll, t0 if start is None else start, method="L-BFGS-B", bounds=[(-8, 8)] * 11, options={"maxiter": 300})
    lW, lP, kap, th, T, f = unpack(r.x)
    return LatentClassModel(lW, lP, float(logit((wt * y).sum() / n)),
                            {"coordinates": r.x, "kappa": float(kap), "rho_hat": float(kap ** 2), "theta": th.tolist(), "fidelity": f.tolist(), "converged": bool(r.success)})


def design_effect(adj, present):
    """1 + (n-1) * density, the aggregate dependence summary; returns the (n-1)*density part."""
    n = present.sum(1)
    e = (adj & present[:, :, None] & present[:, None]).sum((1, 2))
    return e / np.maximum(n, 1)


def fit_aggregate_discount(llr, dep, y, prior_logit) -> float:
    """r in [0,1] such that logit q = prior + LLR_blind / (1 + r * dep)."""
    def loss(r):
        s = prior_logit + llr / (1 + r * dep); return np.mean(np.logaddexp(0, s) - y * s)
    g = np.linspace(0, 1, 101); return float(g[np.argmin([loss(r) for r in g])])
