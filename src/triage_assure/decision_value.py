"""One-step decision value of information.

For candidate a, G' is the graph after adding a under the declared edge rule. A
candidate can bridge components, so the current posterior is re-evaluated under
G'; then sum_o P(o | E, G', a) q'(o, a) = q_G' exactly, and the gross DVI is
non-negative by Jensen's inequality because L* is concave.
"""
from __future__ import annotations
import numpy as np
from scipy.special import expit, logsumexp
from .calibration import apply_platt
from .decision import optimal_loss


def entropy(q):
    q = np.clip(q, 1e-12, 1 - 1e-12); return -(q * np.log(q) + (1 - q) * np.log1p(-q))


def lookahead(model, obs, labels, tier, link):
    """link (n, a, q): prospective edges from candidate a to executed observations.
    Returns raw logits: base (n, a), post (n, a, o) and predictive (n, a, o)."""
    n, Q = obs.shape
    logS, phi = model.component_terms(obs, labels, tier)
    h = (labels[:, :, None] == np.arange(Q)).astype(float)
    hit = (np.einsum("naq,nqc->nac", (link & (obs >= 0)[:, None]).astype(float), h) > 0).astype(float)
    merged = np.einsum("nac,nyzc->nayz", hit, logS)
    rest = phi.sum(-1)[:, None] - np.einsum("nac,nyc->nay", hit, phi)       # n a y
    add = model.logW[:, :, tier].transpose(2, 0, 1, 3)                      # a y z o
    lp = model.logPz[None, None, :, :, None]
    joint_o = logsumexp(merged[..., None] + add[None] + lp, axis=3) + rest[..., None]   # n a y o
    joint = logsumexp(merged + model.logPz[None, None], axis=3) + rest                  # n a y
    base = model.prior_logit + joint[..., 1] - joint[..., 0]
    post = model.prior_logit + joint_o[:, :, 1] - joint_o[:, :, 0]
    q = expit(base)[..., None]; cond = np.exp(joint_o - joint[..., None])
    return base, post, q * cond[:, :, 1] + (1 - q) * cond[:, :, 0]


def dvi(base, post, pred, platt=(0.0, 1.0)):
    """Gross DVI and expected entropy reduction, both on the calibrated scale."""
    q0, q1 = apply_platt(platt, base), apply_platt(platt, post)
    gross = optimal_loss(q0) - (pred * optimal_loss(q1)).sum(-1)
    eig = entropy(q0) - (pred * entropy(q1)).sum(-1)
    return gross, eig
