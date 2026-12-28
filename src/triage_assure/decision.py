"""Terminal decisions and the loss they imply."""
from __future__ import annotations
import numpy as np

DISMISS, ESCALATE, CONTINUE = 0, 1, 2
TAU_D, TAU_E = 0.04, 0.60
C_FN, C_FE = 24.0, 1.0     # the only cost ratio for which tau_D = C_FE/(C_FE+C_FN) = 0.04


def optimal_loss(q):
    """L*(q) = min(C_FN q, C_FE (1-q)); concave, with its kink at tau_D."""
    q = np.asarray(q); return np.minimum(C_FN * q, C_FE * (1 - q))


def decide(q, gates_pass, mandatory, exhausted, tau_d: float = TAU_D, tau_e: float = TAU_E):
    """Mandatory escalation first; an exhausted budget escalates and never dismisses."""
    q = np.asarray(q)
    d = np.where(q >= tau_e, ESCALATE, np.where((q <= tau_d) & gates_pass, DISMISS, CONTINUE))
    d = np.where((d == CONTINUE) & exhausted, ESCALATE, d)
    return np.where(mandatory, ESCALATE, d)
