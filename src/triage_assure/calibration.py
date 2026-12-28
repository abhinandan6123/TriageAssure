"""Platt scaling fitted on calibration campaigns that the risk model never saw."""
from __future__ import annotations
import numpy as np
from scipy.optimize import minimize


def fit_platt(s: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    s = np.clip(s, -30, 30)
    f = lambda p: np.mean(np.logaddexp(0, p[0] + p[1] * s) - y * (p[0] + p[1] * s))
    g = lambda p: (lambda e: np.array([e.mean(), (e * s).mean()]))(1 / (1 + np.exp(-(p[0] + p[1] * s))) - y)
    a, b = minimize(f, [0.0, 1.0], jac=g, method="BFGS").x
    return float(a), float(max(b, 1e-3))       # slope kept positive so ranking is preserved


def apply_platt(p: tuple[float, float], s: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-np.clip(p[0] + p[1] * np.clip(s, -30, 30), -35, 35)))


def grouped_split(campaign: np.ndarray, fractions, rng) -> list[np.ndarray]:
    """Row indices per partition; a campaign is never divided."""
    ids = rng.permutation(np.unique(campaign)); cut = np.round(np.cumsum(fractions)[:-1] * len(ids)).astype(int)
    return [np.flatnonzero(np.isin(campaign, part)) for part in np.split(ids, cut)]
