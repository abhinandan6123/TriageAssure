"""Robust component closure (RCC).

The true grouping of the evidence is unknown. Metadata supply a bracket: a lower
graph with only certain links (equal record identifiers) and an upper graph with
every link that cannot be excluded. RCC evaluates the posterior under the least
favourable partition between them,
    max over H, lower <= H <= upper, of  sum over blocks of H of phi(block),
and closes only if that value is below the threshold. The maximum splits over the
components of the upper graph. Within one of them it is solved exactly by dynamic
programming over multisets of lower-component compositions.
ERROR outcomes carry no information and are left out.
"""
from __future__ import annotations
import numpy as np
from scipy.special import logsumexp
from .connected_components import component_labels, composition

INFORMATIVE = 3        # MALICIOUS_IND, BENIGN_CORROB, EMPTY


class BlockSolver:
    """Exact worst-case (largest) evidence for one upper component. Results are cached by composition multiset."""
    def __init__(self, model):
        lw = model.logW[:, :, 0, :INFORMATIVE]; self.lw, self.lp = lw, model.logPz; self.cache = {}

    def phi(self, k):
        """k (..., 3) outcome counts -> log-likelihood ratio of one block."""
        s = np.einsum("...o,yzo->...yz", np.asarray(k, float), self.lw) + self.lp
        t = logsumexp(s, axis=-1); return t[..., 1] - t[..., 0]

    def worst(self, fine):
        """fine: iterable of 3-tuples, one per lower component inside this upper component."""
        key = tuple(sorted(f for f in map(tuple, fine) if sum(f)))
        if key not in self.cache: self.cache[key] = self._solve(key)
        return self.cache[key]

    def _solve(self, key):
        if not key: return 0.0
        types = sorted(set(key)); n = np.array([key.count(t) for t in types]); T = np.array(types)
        dims = n + 1; stride = np.r_[1, np.cumprod(dims)[:-1]]; N = int(np.prod(dims))
        states = (np.arange(N)[:, None] // stride) % dims                      # every sub-multiset, in mixed radix order
        value = self.phi(states @ T); best = np.zeros(N)
        for s in range(1, N):
            c = states[s]; lead = int(np.argmax(c > 0))                        # the block holding one copy of the first type present
            sub = np.flatnonzero((states[:s + 1] <= c).all(1) & (states[:s + 1, lead] > 0))
            best[s] = (value[sub] + best[s - sub]).max()                       # index arithmetic is exact in mixed radix
        return float(best[-1])


class SetSolver:
    """BlockSolver for several parameter vectors at once: one dynamic programme, vectorised over the models."""
    def __init__(self, models):
        self.lw = np.stack([m.logW[:, :, 0, :INFORMATIVE] for m in models]); self.lp = np.stack([m.logPz for m in models]); self.cache = {}

    def phi(self, k):
        """k (N, 3) counts -> (models, N) log-likelihood ratios."""
        t = logsumexp(np.einsum("no,myzo->mnyz", np.asarray(k, float), self.lw) + self.lp[:, None], axis=-1); return t[..., 1] - t[..., 0]

    def worst(self, fine):
        key = tuple(sorted(f for f in map(tuple, fine) if sum(f)))
        if key not in self.cache: self.cache[key] = self._solve(key)
        return self.cache[key]

    def _solve(self, key):
        if not key: return np.zeros(len(self.lw))
        types = sorted(set(key)); n = np.array([key.count(t) for t in types]); dims = n + 1; stride = np.r_[1, np.cumprod(dims)[:-1]]; N = int(np.prod(dims))
        states = (np.arange(N)[:, None] // stride) % dims; value = self.phi(states @ np.array(types)); best = np.zeros((len(self.lw), N))
        for s in range(1, N):
            c = states[s]; lead = int(np.argmax(c > 0)); sub = np.flatnonzero((states[:s + 1] <= c).all(1) & (states[:s + 1, lead] > 0)); best[:, s] = (value[:, sub] + best[:, s - sub]).max(1)
        return best[:, -1]


def upper_blocks(obs, lower_adj, upper_adj):
    """For every alert, the compositions of the lower components inside each upper component."""
    p = obs >= 0; lo = component_labels(lower_adj, p); up = component_labels(upper_adj | lower_adj, p); k = composition(lo, obs)[..., :INFORMATIVE].tolist(); out = []
    for i in range(len(obs)):
        blocks = {}
        for c in sorted(set(lo[i][p[i]].tolist())): blocks.setdefault(int(up[i, c]), []).append(tuple(k[i][c]))
        out.append(list(blocks.values()))
    return out


def robust_llr_set(models, obs, lower_adj, upper_adj, solver=None):
    """(models, alerts): largest log-likelihood ratio over all partitions between the two graphs, for each parameter vector.
    Pass a SetSolver built from the same models to reuse solved cases between calls."""
    sol = solver or SetSolver(models); out = np.zeros((len(sol.lw), len(obs)))
    for i, blocks in enumerate(upper_blocks(obs, lower_adj, upper_adj)):
        for b in blocks: out[:, i] += sol.worst(b)
    return out


def robust_llr(model, obs, lower_adj, upper_adj):
    """The same for one parameter vector. Single-tier catalogues."""
    return robust_llr_set([model], obs, lower_adj, upper_adj)[0]


def averaged_llr(model, obs, lower_adj, upper_adj, alpha, cache=None):
    """Linkage averaging: log P(E | Y=1) - log P(E | Y=0) with the grouping integrated out over all partitions between the
    two graphs. Partitions get Chinese-restaurant weights prod_C alpha (|C|-1)!. Same recursion as RCC, with sums for maxima."""
    lw, lp = model.logW[:, :, 0, :INFORMATIVE], model.logPz; cache = {} if cache is None else cache; out = np.zeros(len(obs))
    fact = np.array([1.] + [float(np.prod(np.arange(1, m + 1))) for m in range(1, 65)])
    def solve(key):
        types = sorted(set(key)); n = np.array([key.count(t) for t in types]); T = np.array(types); dims = n + 1; stride = np.r_[1, np.cumprod(dims)[:-1]]; N = int(np.prod(dims)); st = (np.arange(N)[:, None] // stride) % dims
        K = st @ T; like = np.exp(np.einsum("no,yzo->nyz", K.astype(float), lw) + lp).sum(-1) * (alpha * fact[np.maximum(K.sum(1), 1) - 1])[:, None]; Z = np.ones((N, 2))
        for s in range(1, N):
            c = st[s]; l = int(np.argmax(c > 0)); sub = np.flatnonzero((st[:s + 1] <= c).all(1) & (st[:s + 1, l] > 0)); b = st[sub].copy(); b[:, l] -= 1; a = c.copy(); a[l] -= 1        # the block of one labelled item of type l
            Z[s] = ((fact[a] / (fact[b] * fact[a - b])).prod(1)[:, None] * like[sub] * Z[s - sub]).sum(0)
        return float(np.log(Z[-1, 1]) - np.log(Z[-1, 0]))
    for i, blocks in enumerate(upper_blocks(obs, lower_adj, upper_adj)):
        for b in blocks:
            key = tuple(sorted(f for f in b if sum(f)))
            if key: out[i] += cache[key] if key in cache else cache.setdefault(key, solve(key))
    return out


def bracket_holds(lower_adj, upper_adj, true_group, present):
    """True where the real grouping lies between the graphs (validation only)."""
    lo = component_labels(lower_adj, present); up = component_labels(upper_adj | lower_adj, present); pair = present[:, :, None] & present[:, None]
    same = lambda a: a[:, :, None] == a[:, None]
    return ~((same(lo) & ~same(true_group) & pair).any((1, 2)) | (same(true_group) & ~same(up) & pair).any((1, 2)))


def minimum_components(prior: float, tau: float, gain: float) -> int:
    """Corollary: fewest distinct benign components that can justify closure when repeats add nothing."""
    lo = lambda v: np.log(v / (1 - v)); return max(1, int(np.ceil((lo(prior) - lo(tau)) / gain - 1e-12)))
