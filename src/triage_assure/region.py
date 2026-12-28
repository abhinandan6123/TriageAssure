"""A continuous parameter region for the component model, and the certified maximum of the attack log-odds over it.

RCC (robust.py) and the finite sets of RCC+ / AP-RDC (certify.py) are not changed by this module.

Parameters. Given the marginals m_y(o) = P(o | Y=y) for o in (malicious, benign, empty), only three numbers describe the dependence:
theta_0, theta_1 (chance of a malicious-looking activity) and kappa. With s = kappa / (theta_1 - theta_0),
    P(o | z=1, y) = m_y + (1 - theta_y) s (m_1 - m_0),     P(o | z=0, y) = m_y - theta_y s (m_1 - m_0).
The parameter vector is x = (theta_0, theta_1, kappa, m_1(M), m_1(B), m_1(E), m_0(M), m_0(B), m_0(E)), plus the prior.

Region. Marginals and prior: simultaneous max-t intervals from a bootstrap of whole campaigns. Dependence: all cells of a grid whose
composite likelihood-ratio statistic is below a bootstrap critical value. The statistic uses every pair and every triple of linked
results, each conditional on its results being malicious or benign. Only the outcomes of the pair or triple itself decide whether it is
seen, so these conditional likelihoods are exact and the selection by visible identifiers does not bias them.
Coverage is asymptotic. It is measured in Experiment 18 and never assumed.

Maximum. The region is a union of boxes. Every box gets an upper bound (the smaller of an interval bound and a mean-value bound) and a value
at a point inside it. Branch and bound splits boxes until upper - lower <= eps. The upper value is returned for certification.
Boxes near the edge can contain impossible models, with a negative P(o|z,y). Such entries are held at FLOOR. This can only enlarge the bound
for the real models in the box, which are not affected.
The arithmetic is ordinary double precision, not outward rounding; a margin of 1e-9 is added to every upper bound."""
from __future__ import annotations
from dataclasses import dataclass, field
import numpy as np
from scipy.special import expit, logit
from .certify import exact_max
from .connected_components import composition
from .robust import upper_blocks

NAMES = ("theta_0", "theta_1", "kappa", "m1_M", "m1_B", "m1_E", "m0_M", "m0_B", "m0_E"); MARGIN = 1e-9; FLOOR = 1e-12      # smallest channel entry; one malicious-looking activity cannot rule out a benign result completely


# ---------------------------------------------------------------- model at a point
def channel(x):
    """x (..., 9) -> W (..., y, z, o) = P(o | z, y), and theta (..., y)."""
    x = np.asarray(x, float); t = x[..., :2]; s = x[..., 2] / (t[..., 1] - t[..., 0]); m = np.stack([x[..., 6:9], x[..., 3:6]], -2); D = (m[..., 1, :] - m[..., 0, :])[..., None, :]
    return np.stack([m - (t * s[..., None])[..., None] * D, m + ((1 - t) * s[..., None])[..., None] * D], -2), t


def block_evidence(x, k):
    """phi of compositions k (K, 3) at points x (N, 9) -> (K, N)."""
    W, t = channel(x)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.einsum("ko,nyzo->knyz", np.asarray(k, float), np.log(np.maximum(W, FLOOR))); a, b = s[..., 1] + np.log(t), s[..., 0] + np.log1p(-t); L = np.logaddexp(a, b)
    return L[..., 1] - L[..., 0]


def from_model(m):
    """The point x that describes a fitted or true LatentClassModel with one tier and two classes."""
    W = np.exp(m.logW[:, :, 0, :3]); t = np.exp(m.logPz)[:, 1]; mm = np.einsum("yz,yzo->yo", np.exp(m.logPz), W); D = mm[1] - mm[0]; s = ((W[:, 1] - W[:, 0]) @ D / (D @ D)).mean(); return np.r_[t[0], t[1], s * (t[1] - t[0]), mm[1], mm[0]]


# ---------------------------------------------------------------- bounds on a box
def _box(lo, hi):
    """Interval enclosures on boxes lo, hi (N, 9): W (N, y, z, o), and of its partial derivatives (N, 9, y, z, o)."""
    N = len(lo); t0, t1, kp = [(lo[:, j], hi[:, j]) for j in range(3)]; gap = (np.maximum(t1[0] - t0[1], 1e-6), np.maximum(t1[1] - t0[0], 1e-6))
    # a_y = (1-theta_y) s, b_y = theta_y s: increasing in kappa and theta_0, decreasing in theta_1
    A = lambda f: (f(kp[0], t0[0], t1[1]) / gap[1], f(kp[1], t0[1], t1[0]) / gap[0]); a = [A(lambda k, u, v: k * (1 - u)), A(lambda k, u, v: k * (1 - v))]; b = [A(lambda k, u, v: k * u), A(lambda k, u, v: k * v)]
    m1, m0 = (lo[:, 3:6], hi[:, 3:6]), (lo[:, 6:9], hi[:, 6:9]); D = (m1[0] - m0[1], m1[1] - m0[0]); Wl, Wh = np.zeros((N, 2, 2, 3)), np.zeros((N, 2, 2, 3)); dl, dh = np.zeros((N, 9, 2, 2, 3)), np.zeros((N, 9, 2, 2, 3))
    s = (kp[0] / gap[1], kp[1] / gap[0]); mul = lambda p, q: (lambda v: (v.min(0), v.max(0)))(np.stack([p[i] * q[j] for i in (0, 1) for j in (0, 1)])); col = lambda p: (p[0][:, None], p[1][:, None])
    for y in (0, 1):
        for z in (0, 1):
            c, g = (a[y], 1.) if z else (b[y], -1.); v = [((m1 if y else m0)[iy if y else ix]) + g * c[ic][:, None] * (m1[iy] - m0[ix]) for ic in (0, 1) for iy in (0, 1) for ix in (0, 1)]; Wl[:, y, z], Wh[:, y, z] = np.min(v, 0), np.max(v, 0)          # multi-affine: extremes lie at corners
            # derivative of the coefficient c with respect to theta_0, theta_1, kappa
            u, w, tt = (1 - t0[1], 1 - t0[0]), (1 - t1[1], 1 - t1[0]), None; g2 = (gap[0] ** 2, gap[1] ** 2)
            if z: num0 = w; num1 = (-(1 - t0[0]), -(1 - t0[1])) if y == 0 else (-(1 - t0[0]), -(1 - t0[1])); dk = (u if y == 0 else w)
            else: num0 = t1 if y == 0 else t1; num1 = (-t0[1], -t0[0]); dk = (t0 if y == 0 else t1)
            q = lambda n: mul(n, (kp[0] / g2[1], kp[1] / g2[0])); d = [q(num0), q(num1), mul(dk, (1 / gap[1], 1 / gap[0]))]
            for j in range(3): r = mul(col(d[j]), D); dl[:, j, y, z], dh[:, j, y, z] = (r[0], r[1]) if z else (-r[1], -r[0])
            e = (np.eye(3)[None], np.eye(3)[None])
            for j, base, sg in ((3, float(y == 1), g), (6, float(y == 0), -g)):
                x0, x1 = base + sg * c[0], base + sg * c[1]
                for o in range(3): dl[:, j + o, y, z, o], dh[:, j + o, y, z, o] = np.minimum(x0, x1), np.maximum(x0, x1)
    flat = (Wl <= FLOOR)[:, None]; dl, dh = np.where(flat, np.minimum(dl, 0), dl), np.where(flat, np.maximum(dh, 0), dh)            # below FLOOR the entry is held constant, so a zero derivative must be allowed
    return np.maximum(Wl, 0), np.maximum(Wh, FLOOR), dl, dh, s


def upper_and_lower(lo, hi, k, enclosure=None):
    """For compositions k (K, 3) and boxes (N): upper bound of phi on each box (K, N) and the gradient intervals (K, N, 9)."""
    k = np.asarray(k, float); Wl, Wh, dl, dh, _ = _box(lo, hi) if enclosure is None else enclosure; tl, th = lo[:, :2], hi[:, :2]
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        ll, lh = np.log(np.maximum(Wl, FLOOR)), np.log(np.maximum(Wh, FLOOR)); Sl, Sh = np.einsum("ko,nyzo->knyz", k, ll), np.einsum("ko,nyzo->knyz", k, lh); mix = lambda S, t: np.logaddexp(S[..., 1] + np.log(t), S[..., 0] + np.log1p(-t))
        U1 = np.maximum(mix(Sh[:, :, 1], tl[:, 1]), mix(Sh[:, :, 1], th[:, 1])); L0 = np.minimum(mix(Sl[:, :, 0], tl[:, 0]), mix(Sl[:, :, 0], th[:, 0])); natural = U1 - L0
        rl, rh = Sl[..., 1] - Sh[..., 0] + logit(tl), Sh[..., 1] - Sl[..., 0] + logit(th); pl, ph = expit(rl), expit(rh)              # posterior of z = 1 in each class
        W1, W2 = 1 / np.maximum(Wh, FLOOR), 1 / np.maximum(Wl, FLOOR); v = np.stack([dl * W1[:, None], dl * W2[:, None], dh * W1[:, None], dh * W2[:, None]]); gl, gh = np.einsum("ko,njyzo->knjyz", k, v.min(0)), np.einsum("ko,njyzo->knjyz", k, v.max(0))
        # convex combination p g1 + (1-p) g0 with p in [pl, ph]
        P = lambda p, x: p[:, :, None] * x[..., 1] + (1 - p[:, :, None]) * x[..., 0]; Gl, Gh = np.minimum(P(pl, gl), P(ph, gl)), np.maximum(P(pl, gh), P(ph, gh))
        # second enclosure of the same sums, free of 1/W: weight(z) k_o / W(o) = weight(z) k_o W(o)^(k_o - 1) prod_{others} W^k / L stays finite when a channel entry reaches zero
        lt = lambda t, S, z: (np.log(t) if z else np.log1p(-t)); Ll = np.stack([np.minimum(mix(Sl[:, :, y], tl[:, y]), mix(Sl[:, :, y], th[:, y])) for y in (0, 1)], -1); Lh = np.stack([np.maximum(mix(Sh[:, :, y], tl[:, y]), mix(Sh[:, :, y], th[:, y])) for y in (0, 1)], -1); Bl, Bh = np.zeros_like(Gl), np.zeros_like(Gh)
        for z in (0, 1):
            tz = (tl, th) if z else (th, tl)
            for o in range(3):
                kk = k[:, o]; on = kk > 0
                if not on.any(): continue
                kr = k[on].copy(); kr[:, o] -= 1; cl = np.log(kk[on])[:, None, None] + lt(tz[0], 0, z)[None] + np.einsum("ko,nyo->kny", kr, ll[:, :, z]) - Lh[on]; ch = np.log(kk[on])[:, None, None] + lt(tz[1], 0, z)[None] + np.einsum("ko,nyo->kny", kr, lh[:, :, z]) - Ll[on]; cl, ch = np.exp(np.minimum(cl, 600))[:, :, None], np.exp(np.minimum(ch, 600))[:, :, None]; a1, a2 = dl[None, :, :, :, z, o], dh[None, :, :, :, z, o]
                Bl[on] += np.minimum(cl * a1, ch * a1); Bh[on] += np.maximum(cl * a2, ch * a2)
        Gl, Gh = np.fmax(Gl, Bl), np.fmin(Gh, Bh)
        for y in (0, 1):                                                                                                               # the explicit dependence of the mixture weight on theta_y
            f = [pp / tt - (1 - pp) / (1 - tt) for pp in (pl[..., y], ph[..., y]) for tt in (tl[:, y], th[:, y])]; Gl[:, :, y, y] += np.min(f, 0); Gh[:, :, y, y] += np.max(f, 0)
        g = (Gl[..., 1] - Gh[..., 0], Gh[..., 1] - Gl[..., 0]); r = (hi - lo) / 2; c = (lo + hi) / 2; mv = block_evidence(c, k) + (np.maximum(np.abs(g[0]), np.abs(g[1])) * r).sum(-1)
    up = np.fmin(natural, np.where(np.isfinite(mv), mv, np.inf)); return up + MARGIN, g


# ---------------------------------------------------------------- the region
@dataclass
class Region:
    lo: np.ndarray                      # (boxes, 9)
    hi: np.ndarray
    prior_logit: float                  # upper prior log-odds
    info: dict = field(default_factory=dict)
    def __post_init__(self):
        """Hulls of up to 27 neighbouring cells. A hull may be larger than the cells in it, so it serves for upper bounds only."""
        d = self.hi[:, :3] - self.lo[:, :3]; key = np.floor((self.lo[:, :3] - self.lo[:, :3].min(0)) / np.maximum(d.max(0), 1e-12) / 3 + 1e-6).astype(int); _, self.member = np.unique(key, axis=0, return_inverse=True); self.member = self.member.ravel(); n = self.member.max() + 1; a, b = np.full((n, 9), np.inf), np.full((n, 9), -np.inf); np.minimum.at(a, self.member, self.lo); np.maximum.at(b, self.member, self.hi); self.parents = (a, b)
    def contains(self, x, prior_logit=None): x = np.asarray(x, float); return bool(((x >= self.lo - 1e-12) & (x <= self.hi + 1e-12)).all(1).any() and (prior_logit is None or prior_logit <= self.prior_logit))
    def sample(self, rng, n):
        """Random points inside the region (for tests)."""
        i = rng.integers(0, len(self.lo), n); return self.lo[i] + (self.hi[i] - self.lo[i]) * rng.random((n, 9))


def linked_counts(o, ids_lab, y, campaign):
    """Sufficient statistics per campaign: (C, y, 7) = pairs (MM, MB, BB) and triples (MMM, MMB, MBB, BBB) of linked results; (C, y, 4) outcome counts; alerts and attacks."""
    k = composition(ids_lab, o); a, b = k[..., 0], k[..., 1]; c2, c3 = (lambda v: v * (v - 1) // 2), (lambda v: v * (v - 1) * (v - 2) // 6); S = np.stack([c2(a), a * b, c2(b), c3(a), c2(a) * b, a * c2(b), c3(b)], -1).sum(1); _, code = np.unique(campaign, return_inverse=True); C = code.max() + 1
    out, M = np.zeros((C, 2, 7)), np.zeros((C, 2, 4)); np.add.at(out, (code, y), S); np.add.at(M, (code, y), np.stack([(o == v).sum(1) for v in range(4)], 1)); return out, M, np.bincount(code), np.bincount(code, y)


def _cells(step_t=.04, step_k=.05, min_gap=.1):
    t = np.arange(0, 1 - 1e-9, step_t); kk = np.arange(0, 1 - 1e-9, step_k); g = np.stack(np.meshgrid(t, t, kk, indexing="ij"), -1).reshape(-1, 3); h = np.array([step_t, step_t, step_k]); lo = np.maximum(g, [.005, .005, 1e-6]); hi = np.minimum(g + h, [.995, .995, 1.]); ok = lo[:, 1] - hi[:, 0] >= min_gap - 1e-9; return lo[ok], hi[ok]


def _pair_table(x):
    """log conditional probabilities (N, y, 7) of linked pairs and triples given that every result is malicious or benign."""
    W, t = channel(x); w = np.maximum(W[..., :2], 1e-12); P = np.stack([1 - t, t], -1); M, B = w[..., 0], w[..., 1]; T = M + B; s = lambda v: np.log((P * v).sum(-1)); p2, p3 = s(T ** 2), s(T ** 3); return np.stack([s(M * M) - p2, s(M * B) - p2, s(B * B) - p2, s(M ** 3) - p3, s(M * M * B) - p3, s(M * B * B) - p3, s(B ** 3) - p3], -1)


def _valid(x4):
    """Smallest channel entry r(o|z) for points (N, 3) of (theta, kappa) and marginals m (y, 4): negative values are impossible models."""
    x, m = x4; t0, t1 = x[:, 0], x[:, 1]; D = (m[1] - m[0])[None] / (t1 - t0)[:, None]; return np.minimum((m[0] - t0[:, None] * D).min(1), (m[0] + (1 - t0[:, None]) * D).min(1))


def _grid(lo, hi, n):
    e = [np.linspace(a, b, n + 1) for a, b in zip(lo, hi)]; g = np.stack(np.meshgrid(*[v[:-1] for v in e], indexing="ij"), -1).reshape(-1, 3); h = np.array([v[1] - v[0] for v in e]); ok = g[:, 1] - (g[:, 0] + h[0]) >= .1 - 1e-9; return g[ok], (g + h)[ok]


def fit_region(o, id_labels, y, campaign, rng, alpha=.05, boot=199, min_blocks=50, resolution=14, wide=60., triple_weight=.25):
    """The region at nominal level 1 - alpha: alpha/2 for marginals and prior, alpha/2 for the dependence. None if the data cannot support one."""
    S, M, n, a = linked_counts(o, id_labels, y, campaign); C = len(n); pairs = S[:, :, :3].sum((0, 2))
    if C < 10 or pairs.min() < min_blocks: return None
    full = lambda th, mm: np.concatenate([th, np.tile(np.r_[mm[1, :3], mm[0, :3]], (len(th), 1))], 1)
    def stat(w, mid):
        mm = np.einsum("c,cyo->yo", w, M) + .5; mm /= mm.sum(1, keepdims=True); v = _valid((mid, mm)) > -.02; ll = np.full(len(mid), -np.inf); ll[v] = np.einsum("nyj,yj->n", _pair_table(full(mid[v], mm)), np.einsum("c,cyj->yj", w, S)); q = (w @ a + .5) / (w @ n + 1); return ll, np.r_[np.log(mm[1, :3]), np.log(mm[0, :3]), logit(q)]
    S = S * np.r_[1, 1, 1, [triple_weight] * 4]                    # any fixed weight keeps the estimating equation unbiased; triples repeat the information of pairs
    W = [np.bincount(rng.integers(0, C, C), minlength=C).astype(float) for _ in range(boot)]
    # first pass on a coarse grid, only to find the part of the space where any bootstrap sample or the data put their maximum; second pass on a fine grid there
    lo, hi = _cells(); mid = (lo + hi) / 2; ll, est = stat(np.ones(C), mid)
    if not np.isfinite(ll).any(): return None
    top = [int(np.argmax(ll))] + [int(np.argmax(stat(w, mid)[0])) for w in W[:60]]; z = np.unique(np.r_[top, np.flatnonzero(2 * (ll.max() - ll) <= wide)]); lo, hi = _grid(np.maximum(lo[z].min(0) - .04, [.005, .1, 1e-6]), np.minimum(hi[z].max(0) + .04, [.9, .995, 1.]), resolution); mid = (lo + hi) / 2; ll, est = stat(np.ones(C), mid); best = int(np.argmax(ll)); T, E, where = np.zeros(boot), np.zeros((boot, 7)), np.zeros(boot, int)
    if not np.isfinite(ll[best]): return None
    for b, w in enumerate(W): lb, E[b] = stat(w, mid); where[b] = np.argmax(lb); T[b] = 2 * (lb.max() - lb[best]) if np.isfinite(lb[best]) else np.inf
    c = float(np.quantile(T, 1 - alpha / 2, method="higher")); se = E.std(0, ddof=1) + 1e-9; dev = (est - E) / se; dev[:, :6] = np.abs(dev[:, :6]); tc = float(np.quantile(dev.max(1), 1 - alpha / 2, method="higher"))
    keep = 2 * (ll[best] - ll) <= c; mlo, mhi = np.exp(est[:6] - tc * se[:6]), np.minimum(np.exp(est[:6] + tc * se[:6]), .999)
    # neighbours: a cell also counts if a face neighbour of it is kept, because the statistic was evaluated at centres only
    near = keep.copy(); step = [np.unique(lo[:, j]) for j in range(3)]; pos = np.stack([np.searchsorted(step[j], lo[:, j]) for j in range(3)], 1); index = {tuple(p): i for i, p in enumerate(pos)}
    for i in np.flatnonzero(keep):
        for j in range(3):
            for d in (-1, 1):
                p = pos[i].copy(); p[j] += d; h = index.get(tuple(p))
                if h is not None and np.isfinite(ll[h]): near[h] = True
    # goodness of fit: observed minus fitted shares of the pair and triple outcomes (10 free cells), with a covariance and a null distribution from the same bootstrap
    def residual(w, i):
        mm = np.einsum("c,cyo->yo", w, M) + .5; mm /= mm.sum(1, keepdims=True); q = np.einsum("c,cyj->yj", w, S); p = np.exp(_pair_table(full(mid[i:i + 1], mm))[0]) * np.array([1, 2, 1, 1, 3, 3, 1.]); share = lambda v, j: v[:, j] / np.maximum(v[:, j].sum(1, keepdims=True), 1e-9); return np.concatenate([(share(q, slice(0, 3)) - p[:, :3])[:, :2].ravel(), (share(q, slice(3, 7)) - p[:, 3:])[:, :3].ravel()])
    r0 = residual(np.ones(C), best); Rb = np.array([residual(w, k) for w, k in zip(W, where)]); inv = np.linalg.pinv(np.cov(Rb.T) + 1e-8 * np.eye(10)); null = np.einsum("bi,ij,bj->b", Rb - r0, inv, Rb - r0); fit = float((1 + (null >= r0 @ inv @ r0).sum()) / (boot + 1))
    L = np.concatenate([lo[near], np.tile(mlo, (near.sum(), 1))], 1); H = np.concatenate([hi[near], np.tile(mhi, (near.sum(), 1))], 1)
    return Region(L, H, float(est[6] + tc * se[6]), {"cells": int(near.sum()), "cells_kept_by_statistic": int(keep.sum()), "campaigns": C, "linked_pairs": pairs.tolist(), "critical_lr": c, "critical_t": tc, "estimate": np.r_[mid[best], np.exp(est[:6])].tolist(), "prior_estimate": float(expit(est[6])), "fit_p": fit, "alpha": alpha})


# ---------------------------------------------------------------- branch and bound
@dataclass
class Result:
    upper: float; lower: float; nodes: int; status: str           # status: "optimal" (gap <= eps), "refused" (a feasible point already exceeds the ceiling), "budget" (stopped early)


def maximise(region: Region, blocks, eps=.1, ceiling=np.inf, max_nodes=20_000, batch=None, add=0.):
    """Certified maximum, over the region and over all groupings, of the attack log-odds of one alert. blocks: output of upper_blocks for it.
    Every returned `upper` is a valid upper bound, whatever the status. add: allowance per block (2 delta + eta)."""
    plus = lambda k: add * (np.asarray(k).sum(1) > 0)[:, None]
    parts = [tuple(sorted(f for f in map(tuple, b) if sum(f))) for b in blocks]; parts = [p for p in parts if p]; P = region.prior_logit
    if not parts: return Result(P, P, 0, "optimal")
    states = max(int(np.prod([p.count(t) + 1 for t in set(p)])) for p in parts); batch = batch or int(np.clip(60_000 // states, 8, 1024)); tot = np.array([np.sum(p, 0) for p in parts]); lo, hi = region.lo, region.hi; 
    def evaluate(lo, hi):
        """Bounds on boxes. If the evidence of every possible block is monotone in a coordinate, its maximum lies on one face, so the box shrinks to that face."""
        lo, hi = lo.copy(), hi.copy()
        for turn in range(2):
            enc = _box(lo, hi); up = np.zeros(len(lo)); gl, gh = np.full(lo.shape, np.inf), np.full(lo.shape, -np.inf)
            def f(k):
                nonlocal gl, gh
                v, g = upper_and_lower(lo, hi, k, enc); z = np.asarray(k).sum(1) > 0; gl, gh = np.fmin(gl, np.where(np.isfinite(g[0][z]), g[0][z], -np.inf).min(0)), np.fmax(gh, np.where(np.isfinite(g[1][z]), g[1][z], np.inf).max(0)); return v + plus(k)
            for p in parts: up += exact_max(p, f, 10 ** 6)[0]
            rise, fall = (gl >= 0) & (hi > lo), (gh <= 0) & (gl < 0) & (hi > lo)
            if not (rise | fall).any() or turn == 1: break
            lo = np.where(rise, hi, lo); hi = np.where(fall, lo, hi)
        at = lambda pt: sum(np.asarray(exact_max(p, lambda k: block_evidence(pt, k) + plus(k), 10 ** 6)[0]) for p in parts); _, g = upper_and_lower(lo, hi, tot, enc); mid = (g[0] + g[1]).sum(0) / 2; c, r = (lo + hi) / 2, (hi - lo) / 2; mid = np.where(np.isfinite(mid), mid, 0)
        w = np.where(np.isfinite(g[1] - g[0]), g[1] - g[0], 1e6).sum(0) * r; return P + up, P + np.maximum(at(c), at(c + r * np.sign(mid))), w + 1e-12 * r, lo, hi
    c = (lo + hi) / 2; quick = P + sum(np.asarray(exact_max(p, lambda k: block_evidence(c, k) + plus(k), 10 ** 6)[0]) for p in parts)
    if quick.max() > ceiling: return Result(np.inf, float(quick.max()), len(lo), "refused")           # a point of the region already exceeds the ceiling; no upper bound was computed
    low = float(quick.max()); nodes = len(lo); dropped = -np.inf                                       # dropped: largest upper bound among boxes that were set aside
    pick = []
    for i in range(0, len(region.parents[0]), batch):                                                 # hulls of neighbouring cells first, so that most cells need no bound of their own
        u, *_ = evaluate(region.parents[0][i:i + batch], region.parents[1][i:i + batch]); nodes += len(u); far = u <= low + eps; dropped = max(dropped, float(u[far].max()) if far.any() else -np.inf); pick += (i + np.flatnonzero(~far)).tolist()
    todo = np.flatnonzero(np.isin(region.member, pick)); u, l, h, w = np.zeros(0), np.zeros((0, 9)), np.zeros((0, 9)), np.zeros((0, 9)); new = (lo[todo], hi[todo], np.full(len(todo), np.inf))
    while True:
        for i in range(0, len(new[0]), batch):
            nu, nv, nw, L, H = evaluate(new[0][i:i + batch], new[1][i:i + batch]); nodes += len(nu); u, l, h, w = np.r_[u, np.minimum(nu, new[2][i:i + batch])], np.concatenate([l, L]), np.concatenate([h, H]), np.concatenate([w, nw]); low = max(low, float(nv.max()))
        if low > ceiling: return Result(np.inf, low, nodes, "refused")
        near = u > low + eps; dropped = max(dropped, float(u[~near].max()) if (~near).any() else -np.inf); u, l, h, w = u[near], l[near], h[near], w[near]
        if not len(u): return Result(max(dropped, low), low, nodes, "optimal")
        if nodes >= max_nodes: return Result(max(dropped, float(u.max())), low, nodes, "budget")
        o = np.argsort(-u)[:batch // 2]; j = w[o].argmax(1); a = np.arange(len(o)); m = (l[o, j] + h[o, j]) / 2; l1, h1, l2, h2 = l[o].copy(), h[o].copy(), l[o].copy(), h[o].copy(); h1[a, j] = m; l2[a, j] = m; new = (np.concatenate([l1, l2]), np.concatenate([h1, h2]), np.r_[u[o], u[o]])
        rest = np.ones(len(u), bool); rest[o] = False; u, l, h, w = u[rest], l[rest], h[rest], w[rest]


class ContinuousCertificate:
    """Upper bound on the attack log-odds of every alert over the whole region and all admissible groupings. Same interface as certify.Certificate."""
    def __init__(self, region, delta=0., gamma=0., eta=0., eps=.1, ceiling=float(logit(.15)), max_nodes=20_000): self.region, self.eps, self.ceiling, self.max_nodes = region, eps, ceiling, max_nodes; self.delta, self.gamma, self.eta = delta, gamma, eta; self.memo = {}; self.log = []
    def bound(self, e):
        out = np.full(len(e.o), np.inf)
        if self.region is None: return out                                                    # no region, no certificate
        for i, b in enumerate(upper_blocks(e.o, e.certain, e.upper)):
            key = tuple(sorted(tuple(sorted(f for f in map(tuple, q) if sum(f))) for q in b if any(sum(f) for f in q)))
            if key not in self.memo: r = maximise(self.region, key, self.eps, self.ceiling, self.max_nodes, add=2 * self.delta + self.eta); self.memo[key] = r; self.log.append((len(key), r.nodes, r.upper - r.lower, r.status))
            out[i] = self.memo[key].upper
        return out + self.gamma          # gamma may be one value per alert


CERTIFIED_CLOSE, INVESTIGATE, MODEL_INVALID = "CERTIFIED CLOSE", "INVESTIGATE", "MODEL INVALID"
def decision(bound, has_benign, region, tau=.04, fit_level=.01):
    """Three states. Without a region, or with a model that its own training data reject, no certificate is issued."""
    if region is None or region.info.get("fit_p", 1.) < fit_level: return np.full(len(bound), MODEL_INVALID, object)
    return np.where((bound <= logit(tau)) & has_benign & np.isfinite(bound), CERTIFIED_CLOSE, INVESTIGATE).astype(object)
