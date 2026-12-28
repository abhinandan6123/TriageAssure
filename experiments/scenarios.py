"""Stress scenarios: corrupted provenance (P1-P10) and shifted evidence models (S0-S7). Ground truth is kept, so every failure can be attributed."""
import numpy as np
from dataclasses import replace
from triage_assure import simulator as S
from triage_assure.evidence import BEN, MAL
from triage_assure.provenance import Metadata, adjacency
from triage_assure.baselines import Evidence


def generate(n, per, rng, alpha=(1., 1.), rho=.75, theta1=.8, channel1=None, beta=(3, 7), kappa_by_source=None):
    """The copying simulator with parameters that may depend on the threat (alpha = (benign, attack)) or on the source."""
    m, q = n * per, 16; camp = np.repeat(np.arange(n), per); y = (rng.random(m) < rng.beta(*beta, n)[camp]).astype(int); al = np.array(alpha, float)[y]; g = np.zeros((m, q), int); size = np.zeros((m, q)); size[:, 0] = 1; k = np.ones(m, int); r = np.arange(m)
    for j in range(1, q): w = size.copy(); w[r, k] += al; c = (w.cumsum(1) > (rng.random(m) * w.sum(1))[:, None]).argmax(1); k += c == k; size[r, c] += 1; g[:, j] = c
    take = lambda a: np.take_along_axis(a, g, 1); p1 = np.where(y == 1, theta1, S.THETA[0, 1]); src = np.broadcast_to(np.arange(q) % 5, (m, q)).copy(); kap = np.full(q, np.sqrt(rho)) if kappa_by_source is None else np.array(kappa_by_source)[np.arange(q) % 5]
    z = np.where(rng.random((m, q)) < kap, take(rng.random((m, q)) < p1[:, None]), rng.random((m, q)) < p1[:, None]).astype(int); R = S.CHANNEL.copy()
    pr = R[z] if channel1 is None else np.where((y == 1)[:, None, None], np.stack([R[0], np.array(channel1)])[z], R[z]); o = np.minimum((pr.cumsum(-1) < rng.random((m, q, 1))).sum(-1), 3)
    ghost = np.where(rng.random((m, q)) < .5, 0, rng.integers(1, 6, (m, q))); host = np.where(rng.random((m, q)) < .9, take(ghost), rng.integers(0, 6, (m, q))); cen = take(rng.uniform(0, 240, (m, q))) + rng.normal(0, 6, (m, q)); half = rng.uniform(8, 16, (m, q)); eid = np.where(((o == MAL) | (o == BEN)) & (rng.random((m, q)) < .6), g, -1)
    return S.Batch(y, camp, o, Metadata(host, cen, half, src, eid), np.zeros(q, int), np.ones(q), {"group": g, "z": z})


def corrupt(b, name, rng):
    """Returns a batch with damaged metadata. Outcomes, labels and the true grouping do not change."""
    M = b.meta; h, c, w, i = M.host.copy(), M.centre.copy(), M.half.copy(), M.event_id.copy(); sh = h.shape; seen = i >= 0; u = rng.random(sh); g = b.latent["group"]
    if name == "P1 ids missing": i[u < .85] = -1
    elif name == "P2 ids wrong": x = seen & (u < .10); i[x] = rng.integers(0, 16, x.sum())
    elif name == "P3 clock drift": x = u < .20; c[x] += rng.choice([-40., 40.], x.sum())
    elif name == "P4 host errors": x = u < .50; h[x] = rng.integers(0, 6, x.sum())
    elif name == "P5 cross-host activity": h = rng.integers(0, 6, sh)
    elif name == "P6 delayed telemetry": x = u < .30; c[x] += rng.exponential(25., x.sum())
    elif name == "P7 wide windows": w *= 3
    elif name == "P8 attacker splits repeats": a = (b.y == 1)[:, None]; x = seen & a & (u < .5); i[x] = 100 + np.broadcast_to(np.arange(sh[1]), sh)[x]; v = a & (rng.random(sh) < .5); c[v] += rng.uniform(-60, 60, v.sum())
    elif name == "P9 shared upstream id": to = np.where(rng.random(sh) < .2, rng.integers(0, 4, sh), np.arange(sh[1])[None]); i[seen] = np.take_along_axis(to, g, 1)[seen]
    elif name != "P0 clean": raise ValueError(name)
    return replace(b, meta=Metadata(h, c, w, M.source, i))


PROVENANCE = ["P0 clean", "P1 ids missing", "P2 ids wrong", "P3 clock drift", "P4 host errors", "P5 cross-host activity", "P6 delayed telemetry", "P7 wide windows", "P8 attacker splits repeats", "P9 shared upstream id"]          # P10, attack-dependent redundancy, is S6 below
SHIFT = {"S0 as trained": {}, "S1 attacks look benign more often (channel)": dict(channel1=(.55, .25, .15, .05)), "S2 stealthier attacks (theta 0.70)": dict(theta1=.70), "S3 stronger dependence (rho 0.95)": dict(rho=.95), "S4 dependence differs by source": dict(kappa_by_source=(1., 1., .5, .5, .8)), "S5 prevalence 0.5": dict(beta=(5, 5)), "S6 redundant attacks, diverse benign": dict(alpha=(4., .5)), "S7 decoys (theta 0.56)": dict(theta1=.56)}


def hardened(b, obs, gap=40.):
    """A more cautious bracket: identifiers are not trusted, and windows within `gap` minutes may concern one activity."""
    e = Evidence.from_batch(b, obs); lo, hi = b.meta.centre - b.meta.half, b.meta.centre + b.meta.half; up = np.maximum(lo[:, :, None], lo[:, None]) - np.minimum(hi[:, :, None], hi[:, None]) <= gap; q = np.arange(up.shape[1]); up[:, q, q] = False; e.certain = np.zeros_like(up); e.upper = up; return e
