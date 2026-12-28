"""Metrics and paired statistics. FDR here is the false DISMISSAL rate FN/(TP+FN)."""
from __future__ import annotations
import numpy as np
from scipy.stats import binomtest


def brier(q, y): return float(np.mean((q - y) ** 2))
def log_loss(q, y):
    q = np.clip(q, 1e-12, 1 - 1e-12); return float(-np.mean(y * np.log(q) + (1 - y) * np.log(1 - q)))


def ece(q, y, bins: int = 10) -> float:
    """Equal-mass bins."""
    parts = np.array_split(np.argsort(q, kind="stable"), bins)
    return float(sum(len(p) * abs(q[p].mean() - y[p].mean()) for p in parts if len(p)) / len(q))


def triage_metrics(dismissed, y, cost, queries) -> dict:
    a = y == 1; d = dismissed
    return {"fdr": float(d[a].mean()), "recall": float(1 - d[a].mean()), "npv": float((y[d] == 0).mean()) if d.any() else float("nan"),
            "escalation_load": float((~d).mean()), "benign_dismissed": float(d[~a].mean()), "cost": float(cost.mean()), "queries": float(queries.mean())}


def sign_flip_p(d: np.ndarray, n_perm: int = 20000, seed: int = 0) -> float:
    """Two-sided paired permutation test on independent replicate differences."""
    d = np.asarray(d, float); d = d[np.isfinite(d)]
    if len(d) == 0 or np.allclose(d, 0): return 1.0
    s = np.random.default_rng(seed).choice([-1.0, 1.0], (n_perm, len(d)))
    return float((1 + (np.abs((s * d).mean(1)) >= abs(d.mean()) - 1e-15).sum()) / (n_perm + 1))


def bootstrap_ci(d, n_boot: int = 10000, seed: int = 0):
    d = np.asarray(d, float); d = d[np.isfinite(d)]
    m = d[np.random.default_rng(seed).integers(0, len(d), (n_boot, len(d)))].mean(1)
    return float(np.quantile(m, .025)), float(np.quantile(m, .975))


def holm(p) -> np.ndarray:
    p = np.asarray(p, float); o = np.argsort(p); m = len(p)
    adj = np.maximum.accumulate((m - np.arange(m)) * p[o]); out = np.empty(m); out[o] = np.minimum(adj, 1); return out


def mcnemar_exact(err_a, err_b) -> dict:
    b = int((err_a & ~err_b).sum()); c = int((~err_a & err_b).sum())
    return {"only_a": b, "only_b": c, "p": float(binomtest(b, b + c, .5).pvalue) if b + c else 1.0}
