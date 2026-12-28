"""Deterministic gates, identical for every scheduler and independent of the risk model."""
from __future__ import annotations
import numpy as np
from .evidence import MAL, BEN, ERR
from .simulator import ANCHORS


def closure_gates(obs: np.ndarray, anchors=ANCHORS) -> np.ndarray:
    """G1 anchors executed; G2 no anchor in ERROR; G3 at least one BENIGN_CORROB."""
    a = obs[:, list(anchors)]
    return (a >= 0).all(1) & (a != ERR).all(1) & (obs == BEN).any(1)


def mandatory_escalation(obs: np.ndarray, anchors=ANCHORS) -> np.ndarray:
    """G4: every anchor returned MALICIOUS_IND."""
    return (obs[:, list(anchors)] == MAL).all(1)


def audit_violations(obs: np.ndarray, dismissed: np.ndarray, anchors=ANCHORS) -> np.ndarray:
    """Independent row-by-row re-check that shares no code with closure_gates."""
    bad = np.zeros(len(obs), bool)
    for i in np.flatnonzero(dismissed):
        r = obs[i].tolist(); a = [r[j] for j in anchors]
        bad[i] = (-1 in a) or (ERR in a) or (BEN not in r) or all(v == MAL for v in a)
    return bad
