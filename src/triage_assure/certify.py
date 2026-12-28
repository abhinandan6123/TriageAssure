"""AP-RDC: provenance-robust certification with explicit allowances. RCC (robust.py) stays the reference implementation.

Certificate on the log-odds scale, for evidence E with admissible groupings H between the lower and the upper graph:
    B(E) = logit(prior_plus) + gamma + max over H of the sum over blocks C of f(C),
    f(C) = phi_plus(C) + 2 delta + eta.
phi_plus  upper value of the block evidence: a point estimate, one member of a parameter set, or a simultaneous band
delta     |log P_true(o_C | y) - log P_model(o_C | y)| <= delta for each block and each y (hence the factor 2)
gamma,eta provenance that depends on the threat: log P(H|Y=1)/P(H|Y=0) <= gamma + eta |H|
Every term is a sum over blocks, so the recursion of RCC still gives the exact maximum. With a point estimate and zero allowances, B is RCC.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
from functools import lru_cache
import numpy as np
from scipy.optimize import linprog
from scipy.special import expit, logit, logsumexp
from .robust import INFORMATIVE, upper_blocks


def block_phi(model, k):
    """phi for compositions k (..., 3)."""
    s = np.einsum("...o,yzo->...yz", np.asarray(k, float), model.logW[:, :, 0, :INFORMATIVE]) + model.logPz; t = logsumexp(s, axis=-1); return t[..., 1] - t[..., 0]


def compositions(n):
    """All (malicious, benign, empty) counts with 1 to n observations."""
    return np.array([(a, b, c) for a in range(n + 1) for b in range(n + 1 - a) for c in range(n + 1 - a - b) if a + b + c])


@dataclass
class Band:
    """Simultaneous upper band for (logit prior, phi of every block with at most n observations)."""
    table: np.ndarray          # (n+1, n+1, n+1), -inf where not covered
    prior_logit: float
    critical: float
    def phi(self, k): k = np.asarray(k, int); return self.table[k[..., 0], k[..., 1], k[..., 2]]


def simultaneous_band(models, n=14, level=.95):
    """models[0] is the fit, the others are refits on bootstrap samples of whole campaigns. Max-t band, one-sided, over all blocks and the prior.
    Its coverage is asymptotic, not guaranteed; Experiment 11b measures it."""
    K = compositions(n); V = np.array([np.r_[m.prior_logit, block_phi(m, K)] for m in models]); se = V[1:].std(0, ddof=1) + 1e-9; T = ((V[0] - V[1:]) / se).max(1); c = float(np.quantile(T, level, method="higher")); up = V[0] + c * se
    t = np.full((n + 1,) * 3, -np.inf); t[tuple(K.T)] = up[1:]; t[0, 0, 0] = 0.; return Band(t, float(up[0]), c)


# ---------------------------------------------------------------- exact maximum and certified bounds
def _types(fine):
    key = sorted(tuple(int(v) for v in f) for f in fine if sum(f)); types = sorted(set(key)); return np.array(types, int).reshape(-1, 3), np.array([key.count(t) for t in types], int)


@lru_cache(maxsize=4096)
def _transitions(dims):
    """States of a multiset of lower blocks and, for each state, the sub-multisets that contain its first remaining block type."""
    dims = np.array(dims); N = int(np.prod(dims)); stride = np.r_[1, np.cumprod(dims)[:-1]]; st = (np.arange(N)[:, None] // stride) % dims
    return st, [np.flatnonzero((st[:s + 1] <= st[s]).all(1) & (st[:s + 1, int(np.argmax(st[s] > 0))] > 0)) for s in range(1, N)]


def exact_max(fine, f, max_states=20_000):
    """(maximum of the sum of f over partitions of the lower blocks `fine`, number of states). None if the state space exceeds max_states.
    f may return one column per model; the maxima are then found for all models at once."""
    T, n = _types(fine)
    if not len(n): return 0.0, 0
    N = int(np.prod((n + 1).astype(object)))
    if N > max_states: return None, N
    st, sub = _transitions(tuple(int(v) for v in n + 1)) if N <= 1500 else _transitions.__wrapped__(tuple(int(v) for v in n + 1)); val = np.array(f(st @ T), float); val[0] = 0; best = np.zeros_like(val)
    for s in range(1, N): j = sub[s - 1]; best[s] = (val[j] + best[s - j]).max(0)
    return (float(best[-1]) if val.ndim == 1 else best[-1]), N


def certified_bounds(fine, f, max_columns=2_000_000, limit=60_000_000):
    """(lower, upper) for the same maximum without solving it. upper: configuration linear programme, solved by column generation with an
    exhaustive pricing step, so its dual value is a valid bound. lower: value of a real partition obtained by rounding.
    If there are too many block types, lower blocks are split into single observations; this only enlarges the set of partitions, so upper stays valid."""
    T, n = _types(fine)
    if not len(n): return 0.0, 0.0
    T0, n0 = T, n
    if np.prod((n + 1).astype(object)) > max_columns: tot = n @ T; j = np.flatnonzero(tot); T = np.eye(3, dtype=int)[j]; n = tot[j]
    dims = n + 1; N = int(np.prod(dims.astype(object))); stride = np.r_[1, np.cumprod(dims)[:-1]]; m = len(n)
    if N > limit: raise ValueError("pricing step too large")
    state = lambda i: (np.asarray(i)[..., None] // stride) % dims; value = np.concatenate([f(state(np.arange(a, min(N, a + 500_000))) @ T) for a in range(0, N, 500_000)]).reshape(dims[::-1]); value.flat[0] = -np.inf
    col = [np.eye(m, dtype=int)[i] for i in range(m)] + [n.copy()]
    for _ in range(500):
        C = np.array(col); r = linprog(-f(C @ T), A_eq=C.T, b_eq=n, bounds=(0, None), method="highs"); lam = -r.eqlin.marginals; g = value.copy()
        for t in range(m): g -= (lam[t] * np.arange(dims[t])).reshape((-1,) + (1,) * t)                    # reduced profit of every possible block
        i = int(np.argmax(g)); worst = max(0.0, float(g.flat[i]))
        if worst < 1e-9: break
        new = [state(i)] + [state(int(np.argmax(np.where(np.arange(dims[t]).reshape((-1,) + (1,) * t) > 0, g, -np.inf)))) for t in range(m)]; col += [c for c in {tuple(c): c for c in new}.values() if not any((c == x).all() for x in col)]
    # any dual vector raised so that every column is feasible gives an upper bound: a block uses at least one item, so adding `worst` to each weight suffices
    upper = float((lam + worst) @ n)
    return _rounded(T0, n0, f, np.array(col) @ T), upper


def _rounded(T, n, f, targets):
    """A feasible partition: greedy filling of the block compositions proposed by the linear programme, then merging or splitting while it helps."""
    items = np.repeat(T, n, axis=0); best = -np.inf
    starts = [np.zeros(len(items), int), np.arange(len(items)), np.where(items[:, 0] > 0, np.arange(len(items)), -1)]
    for t in targets[:40]:
        left = np.array(t, int); g = np.arange(len(items)) + 1
        for i, it in enumerate(items):
            if (it <= left).all(): g[i] = 0; left = left - it
        starts.append(g); starts.append(np.where(g == 0, 0, -2))
    for g in starts:
        _, lab = np.unique(g, return_inverse=True); K = np.zeros((lab.max() + 1, 3), int); np.add.at(K, lab, items); K = K[:200] if len(K) > 200 else K
        if K.sum() != items.sum(): K = np.vstack([K, items.sum(0) - K.sum(0)])
        val = f(K)
        while len(K) > 1:                                                     # best pairwise merge
            i, j = np.triu_indices(len(K), 1); gain = f(K[i] + K[j]) - val[i] - val[j]; m = int(np.argmax(gain))
            if gain[m] <= 1e-12: break
            K[i[m]] += K[j[m]]; K = np.delete(K, j[m], 0); val = f(K)
        best = max(best, float(val.sum()))
    return best


# ---------------------------------------------------------------- the certificate
@dataclass
class Certificate:
    models: list = None                 # finite parameter set; its first member alone gives RCC
    band: Band = None                   # or a simultaneous band
    delta: float = 0.0
    gamma: float = 0.0
    eta: float = 0.0
    prior_plus: float | None = None     # upper prior probability; default: the prior of each parameter vector or of the band
    def __post_init__(self): self._memo = {}

    def _solve(self, key):
        if key not in self._memo:
            add = 2 * self.delta + self.eta; fs = [self.band.phi] if self.band else [lambda k, m=m: block_phi(m, k) for m in self.models]
            v, _ = exact_max(key, lambda k: np.stack([f(k) for f in fs], -1) + add)
            if v is None: v = [certified_bounds(key, lambda k, f=f: f(k) + add)[1] for f in fs]          # too large for the exact solver: an upper bound is safe
            self._memo[key] = np.broadcast_to(v, (len(fs),)).astype(float)
        return self._memo[key]

    def bound(self, e):
        """Upper bound on the attack log-odds of every alert."""
        pri = np.array([self.band.prior_logit] if self.band else [m.prior_logit for m in self.models]) if self.prior_plus is None else np.full(1 if self.band else len(self.models), logit(self.prior_plus)); out = np.zeros(len(e.o))
        for i, blocks in enumerate(upper_blocks(e.o, e.certain, e.upper)):
            s = pri.copy()
            for b in blocks: s = s + self._solve(tuple(sorted(f for f in map(tuple, b) if sum(f))))
            out[i] = s.max()
        return out + self.gamma          # gamma may be one value per alert

    def closes(self, e, tau=.04): return (self.bound(e) <= logit(tau)) & (e.o == 1).any(1)


def with_allowances(c: Certificate, **k) -> Certificate: return replace(c, **k)


def evidence_budget(model, n=14):
    """lambda*: the largest benign evidence (-phi) of one block with at most n observations."""
    return float(-block_phi(model, compositions(n)).min())


def closable(prior, tau, lam, blocks, delta=0., gamma=0., eta=0.):
    """Non-vacuity: closure is possible with at most `blocks` distinct activities iff this is True."""
    return blocks * (lam - 2 * delta - eta) >= logit(prior) + gamma - logit(tau)


def crp_allowance(alpha_attack, alpha_benign, n):
    """(gamma for each alert, eta) when groupings follow Chinese restaurant processes whose concentration depends on the threat.
    log P(H|Y=1)/P(H|Y=0) = |H| log(a1/a0) + sum_{j<n} log((a0+j)/(a1+j)), a constant plus a term per block, so the recursion is unchanged.
    n counts every query, |H| at least the blocks that enter the recursion; the bound is therefore valid for a1 <= a0."""
    if alpha_attack > alpha_benign: raise ValueError("needs alpha_attack <= alpha_benign")
    c = np.r_[0, np.cumsum([np.log((alpha_benign + j) / (alpha_attack + j)) for j in range(int(np.max(n)))])]; return c[np.asarray(n, int)], float(np.log(alpha_attack / alpha_benign))


# ---------------------------------------------------------------- risk budget over closures
def ledger(bound, admissible, tau=.04, cap=.15):
    """Closes alerts in order of arrival while the running sum of (certified risk - tau) over closed alerts stays at or below zero.
    bound, admissible: (alerts,) or (alerts, looks) for an investigator that may stop at any look. Returns (closed, certified risk of the closed ones, look)."""
    b = np.asarray(bound, float); b = b[:, None] if b.ndim == 1 else b; ok = np.asarray(admissible, bool).reshape(b.shape); r = expit(b); s = 0.0; d = np.zeros(len(b), bool); look = np.full(len(b), -1)
    for i in range(len(b)):
        j = np.flatnonzero(ok[i] & (r[i] <= cap) & (s + r[i] - tau <= 1e-12))
        if len(j): d[i] = True; look[i] = j[0]; s += r[i, j[0]] - tau
    return d, r[np.arange(len(b)), np.maximum(look, 0)], look


# ---------------------------------------------------------------- runtime audit: no evidence model needed
def audits_needed(tau, alpha=.05): return int(np.ceil(np.log(alpha) / np.log(1 - tau)))


class AuditCertificate:
    """Anytime-valid test of 'attack share among proposed closures > tau' from audited closures (x = 1 for an attack). Closure is
    released once the wealth reaches 1/alpha. By Ville's inequality a rule whose share exceeds tau is ever released with probability at most alpha."""
    def __init__(self, tau, alpha=.05, bets=(.25, .5, .75, .95)): self.tau, self.alpha = tau, alpha; self.b = np.array(bets); self.logw = np.zeros(len(bets)); self.n = 0
    def update(self, x):
        self.n += 1; self.logw += np.log1p(-self.b * (x - self.tau) / (1 - self.tau)); return self.released
    @property
    def released(self): return bool(logsumexp(self.logw) - np.log(len(self.b)) >= -np.log(self.alpha))
