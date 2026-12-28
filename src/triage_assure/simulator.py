"""Synthetic alerts with a known latent dependence structure.

rho is the correlation, given Y, of the latent indications of two queries in the
same latent group. Per-query marginals P(o | Y) do NOT change with rho, so a
sweep changes dependence and nothing else.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np
from scipy.stats import norm, multivariate_normal
from scipy.optimize import brentq
from .evidence import MAL, BEN
from .provenance import Metadata

THETA = np.array([[0.8, 0.2], [0.2, 0.8]])          # P(z | Y): row Y, column z (z=1 looks malicious)
CHANNEL = np.array([[0.10, 0.55, 0.30, 0.05],        # P(o | z=0): MAL BEN EMPTY ERROR
                    [0.75, 0.05, 0.15, 0.05]])       # P(o | z=1)
FIDELITY = np.array([1.0, 0.7, 0.4])
TIER_COST = np.array([2.0, 1.0, 0.5])
PRIOR = 0.3
ANCHORS = (0, 1)


@dataclass(frozen=True)
class SimConfig:
    rho: float = 0.5
    generator: str = "copy"          # or "copula"
    n_queries: int = 16
    single_tier: bool = True
    p_id_visible: float = 0.6
    group_structure: str = "crp"     # or "pairs"
    host_noise: float = 0.1          # chance that a query names a host other than its activity's
    alpha: float | None = None       # fixed CRP concentration (small = redundant); None = mixed

    def __post_init__(self):
        if not 0 <= self.rho <= 1: raise ValueError("rho must lie in [0, 1]")
        if self.generator not in ("copy", "copula"): raise ValueError("unknown generator")
        if self.group_structure not in ("crp", "pairs"): raise ValueError("unknown group structure")


def tiers(cfg: SimConfig) -> np.ndarray:
    if cfg.single_tier: return np.zeros(cfg.n_queries, int)
    t = np.array([1, 1] + [2, 0, 1] * 4 + [2, 1])     # interleaved, so catalogue order carries no information ranking
    if len(t) != cfg.n_queries: raise ValueError("the tiered catalogue has 16 queries")
    return t


def tier_channel() -> np.ndarray:
    """R[tier, z, o]; lower fidelity shrinks the channel to its z-average."""
    f = FIDELITY[:, None, None]
    return f * CHANNEL[None] + (1 - f) * CHANNEL.mean(0)[None, None]


@dataclass
class Batch:
    y: np.ndarray
    campaign: np.ndarray
    outcome: np.ndarray              # potential outcome of every query (n, Q)
    meta: Metadata
    tier: np.ndarray
    cost: np.ndarray
    latent: dict = field(default_factory=dict)   # group, z: validation and oracle only

    def __len__(self): return len(self.y)


def tetrachoric(rho: float) -> float:
    """Gaussian correlation giving binary correlation rho at P(z=1)=0.8 (same at 0.2)."""
    if rho <= 0: return 0.0
    if rho >= 1: return 1.0
    a, p = norm.ppf(0.8), 0.8
    f = lambda r: (multivariate_normal([0, 0], [[1, r], [r, 1]]).cdf([a, a]) - p * p) / (p * (1 - p)) - rho
    return brentq(f, 0.0, 0.9999)


def simulate(cfg: SimConfig, n_campaigns: int, alerts_per_campaign: int, rng: np.random.Generator) -> Batch:
    n, q = n_campaigns * alerts_per_campaign, cfg.n_queries
    campaign = np.repeat(np.arange(n_campaigns), alerts_per_campaign)
    base = rng.beta(3, 7, n_campaigns)
    y = (rng.random(n) < base[campaign]).astype(int)
    if cfg.group_structure == "pairs":
        g = np.argsort(rng.random((n, q)), 1) // 2
    else:                             # Chinese restaurant process, alert-specific concentration
        alpha = rng.choice([0.5, 2.0, 8.0], n) if cfg.alpha is None else np.full(n, float(cfg.alpha))
        g = np.zeros((n, q), int); size = np.zeros((n, q)); size[:, 0] = 1; k = np.ones(n, int)
        for j in range(1, q):
            w = size.copy(); w[np.arange(n), k] += alpha
            c = (w.cumsum(1) > (rng.random(n) * w.sum(1))[:, None]).argmax(1)
            k += c == k; size[np.arange(n), c] += 1; g[:, j] = c
    p1 = THETA[y, 1]
    take = lambda a: np.take_along_axis(a, g, 1)
    if cfg.generator == "copy":
        shared = take(rng.random((n, q)) < p1[:, None])
        own = rng.random((n, q)) < p1[:, None]
        z = np.where(rng.random((n, q)) < np.sqrt(cfg.rho), shared, own).astype(int)
    else:
        r = tetrachoric(cfg.rho)
        u = np.sqrt(r) * take(rng.standard_normal((n, q))) + np.sqrt(1 - r) * rng.standard_normal((n, q))
        z = (u < norm.ppf(p1)[:, None]).astype(int)
    tier = tiers(cfg)
    probs = tier_channel()[tier[None], z]
    outcome = np.minimum((probs.cumsum(-1) < rng.random((n, q, 1))).sum(-1), 3)
    # Observable provenance. Distinct groups may share a host and overlap by chance;
    # one group may span two hosts.
    ghost = np.where(rng.random((n, q)) < 0.5, 0, rng.integers(1, 6, (n, q)))
    host = np.where(rng.random((n, q)) < 1 - cfg.host_noise, take(ghost), rng.integers(0, 6, (n, q)))
    centre = take(rng.uniform(0, 240, (n, q))) + rng.normal(0, 6, (n, q))
    half = rng.uniform(8, 16, (n, q))
    has_record = (outcome == MAL) | (outcome == BEN)
    eid = np.where(has_record & (rng.random((n, q)) < cfg.p_id_visible), g, -1)
    source = np.broadcast_to(np.arange(q) % 5, (n, q)).copy()
    cost = np.ones(q) if cfg.single_tier else TIER_COST[tier]
    return Batch(y, campaign, outcome, Metadata(host, centre, half, source, eid), tier, cost, {"group": g, "z": z})


def random_investigation(b: Batch, lo: int, hi: int, rng: np.random.Generator) -> np.ndarray:
    """Uniformly random query order, stopped at a uniform depth: ignorable selection by design."""
    n, q = b.outcome.shape
    rank = rng.random((n, q)).argsort(1).argsort(1)
    return np.where(rank < rng.integers(lo, hi + 1, n)[:, None], b.outcome, -1)
