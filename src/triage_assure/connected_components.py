"""Connected components in batch, a union-find reference, and evidence features."""
from __future__ import annotations
import numpy as np
from .evidence import MAL, BEN, EMP, ERR

COUNT_FEATURES = ("c_mal", "c_ben", "c_empty", "c_error")
AGGREGATE_FEATURES = ("edge_density", "edges_per_obs", "n_eff_share", "source_diversity")
COMPONENT_FEATURES = ("n_B", "n_M", "m_B", "m_M")


def component_labels(adj: np.ndarray, present: np.ndarray) -> np.ndarray:
    """Label = smallest member index; -1 where the observation is absent."""
    n, q, _ = adj.shape
    r = (adj & present[:, :, None] & present[:, None]).astype(np.float32)
    r[:, np.arange(q), np.arange(q)] = 1.0
    for _ in range(int(np.ceil(np.log2(max(q, 2))))):
        r = (r @ r > 0).astype(np.float32)
    return np.where(present, np.argmax(r > 0, axis=2), -1)


def union_find_labels(adj: np.ndarray, present: np.ndarray) -> np.ndarray:
    """Reference implementation for one alert, used by the tests."""
    q = len(present); parent = list(range(q))
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for i in range(q):
        for j in range(i + 1, q):
            if adj[i, j] and present[i] and present[j]:
                a, b = find(i), find(j); parent[max(a, b)] = min(a, b)
    return np.array([find(i) if present[i] else -1 for i in range(q)])


def one_hot(labels: np.ndarray) -> np.ndarray:
    return labels[:, :, None] == np.arange(labels.shape[1])[None, None]


def composition(labels: np.ndarray, obs: np.ndarray) -> np.ndarray:
    """(n, component, outcome) counts."""
    h = one_hot(labels).astype(np.int32)
    o = (obs[:, :, None] == np.arange(4)).astype(np.int32)
    return np.einsum("nqc,nqo->nco", h, o)


def features(obs: np.ndarray, adj: np.ndarray, labels: np.ndarray, source: np.ndarray) -> dict[str, np.ndarray]:
    """A malicious component has >=1 MALICIOUS_IND. A benign component has >=1
    BENIGN_CORROB and no MALICIOUS_IND (a conflicted component is not benign).
    m_B and m_M count the outcome-bearing members only, never EMPTY/ERROR."""
    present = obs >= 0
    n = present.sum(1)
    k = composition(labels, obs)
    mal_c = k[..., MAL] > 0
    ben_c = (k[..., BEN] > 0) & ~mal_c
    edges = (adj & present[:, :, None] & present[:, None]).sum((1, 2)) / 2
    dens = edges / np.maximum(n * (n - 1) / 2, 1)
    s = np.where(present, source, -1)
    distinct = np.array([len(set(row[row >= 0])) for row in s])
    return {
        "c_mal": (obs == MAL).sum(1), "c_ben": (obs == BEN).sum(1),
        "c_empty": (obs == EMP).sum(1), "c_error": (obs == ERR).sum(1),
        "edge_density": dens, "edges_per_obs": edges / np.maximum(n, 1),
        "n_eff_share": 1 / (1 + np.maximum(n - 1, 0) * dens),
        "source_diversity": distinct / np.maximum(n, 1),
        "n_B": ben_c.sum(1), "n_M": mal_c.sum(1),
        "m_B": np.where(ben_c, k[..., BEN], 0).max(1), "m_M": k[..., MAL].max(1),
    }


FEATURE_SETS = {
    "M0": COUNT_FEATURES,
    "M1": COUNT_FEATURES + AGGREGATE_FEATURES,
    "M2": COUNT_FEATURES + COMPONENT_FEATURES,
    "M3": COUNT_FEATURES + AGGREGATE_FEATURES + COMPONENT_FEATURES,
}


def design(feats: dict[str, np.ndarray], model: str) -> np.ndarray:
    return np.column_stack([feats[f] for f in FEATURE_SETS[model]]).astype(float)
