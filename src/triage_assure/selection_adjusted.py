"""An alternative estimator for the component model that conditions on how certain links arise.

Certain links come from visible record identifiers, which only malicious or benign results have. A block of linked results is therefore a
selected sample, and the ordinary likelihood of a block is slightly wrong. Two terms avoid this:
  (1) the marginal likelihood of every single observation (all observations are used, so nothing is selected);
  (2) for every linked block, the likelihood of its results GIVEN that each one is malicious or benign.
Term (2) is exact when the other observations of the activity do not affect visibility; the remaining error is small (Experiment 16).
Single evidence tier only, as in the closure experiments."""
from __future__ import annotations
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit, logit, logsumexp
from .connected_components import one_hot
from .risk_model import RIDGE, LatentClassModel


def fit_selection_adjusted(o, labels, y, weights=None, start=None, ridge=RIDGE) -> LatentClassModel:
    n = len(y); wt = np.ones(n) if weights is None else np.asarray(weights, float); h = one_hot(labels).astype(int); M = np.array([[((o == k) & (y == v)[:, None]).sum(1) @ wt for k in range(4)] for v in (0, 1)])
    a, b = (np.einsum("nqc,nq->nc", h, (o == k).astype(int)) for k in (0, 1)); yy = np.repeat(y, a.shape[1]); W = np.repeat(wt, a.shape[1]); a, b = a.ravel(), b.ravel(); s = a + b > 1; U, inv = np.unique(np.column_stack([yy, a, b])[s], axis=0, return_inverse=True); v, i, j = U.T; cnt = np.bincount(inv.ravel(), W[s])

    def unpack(t):
        th = expit(t[:2]); kap = expit(t[2]); X = np.concatenate([t[3:9].reshape(2, 3), np.zeros((2, 1))], 1); r = np.exp(X - logsumexp(X, axis=1, keepdims=True)); P = np.array([[1 - th[0], th[0]], [1 - th[1], th[1]]]); m = P @ r; return kap * r[None] + (1 - kap) * m[:, None], P, m, kap

    def nll(t):
        w, P, m, _ = unpack(t); lw, lp = np.log(w[:, :, :2]), np.log(P); f = logsumexp(lp[v] + i[:, None] * lw[v, :, 0] + j[:, None] * lw[v, :, 1], axis=1) - logsumexp(lp[v] + (i + j)[:, None] * np.log(w[:, :, :2].sum(-1))[v], axis=1); return (-(M * np.log(m)).sum() - (cnt * f).sum() + ridge * (t ** 2).sum()) / wt.sum()

    x = minimize(nll, np.array([-1., 1., 0., .5, 1.5, 1., 2., 0., .5]) if start is None else start, method="L-BFGS-B", bounds=[(-8, 8)] * 9, options={"maxiter": 400}).x; w, P, _, k = unpack(x)
    return LatentClassModel(np.log(np.repeat(w[:, :, None], 3, 2)), np.log(P), float(logit(wt @ y / wt.sum())), {"rho_hat": float(k ** 2), "coordinates": x})
