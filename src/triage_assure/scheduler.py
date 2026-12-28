"""Paired investigation engine. Every policy sees the same alerts, potential
outcomes, anchors, catalogue, costs, budget and gates; only the risk
representation and the selection rule differ."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np
from .calibration import apply_platt
from .connected_components import component_labels, composition
from .decision import TAU_D, TAU_E, decide, DISMISS, CONTINUE
from .decision_value import dvi, lookahead
from .evidence import MAL, BEN
from .provenance import adjacency
from .risk_model import LatentClassModel, design_effect
from .safety_gates import closure_gates, mandatory_escalation
from .simulator import ANCHORS

SELECTION = ("fixed", "cheapest", "information", "dvi")


@dataclass
class RiskView:
    """A risk representation: blind, aggregate, component or oracle."""
    name: str
    model: LatentClassModel
    edge_policy: str
    iou: float = 0.25
    platt: tuple = (0.0, 1.0)
    discount: float = 0.0          # aggregate view only

    def graph(self, batch, obs):
        return adjacency(batch.meta, self.edge_policy, self.iou, id_known=obs >= 0,
                         true_group=batch.latent["group"] if self.edge_policy == "true" else None)

    def state(self, batch, obs):
        adj = self.graph(batch, obs); present = obs >= 0
        if self.name in ("blind", "aggregate"):
            labels = np.where(present, np.arange(obs.shape[1])[None], -1)   # the likelihood ignores edges
        else:
            labels = component_labels(adj, present)
        s = self.model.posterior_logit(obs, labels, batch.tier)
        if self.name == "aggregate":
            s = self.model.prior_logit + (s - self.model.prior_logit) / (1 + self.discount * design_effect(adj, present))
        return adj, labels, s

    def candidate_values(self, batch, obs, adj, labels):
        link = adj if self.name in ("component", "oracle") else np.zeros_like(adj)
        base, post, pred = lookahead(self.model, obs, labels, batch.tier, link)
        if self.name == "aggregate":
            p = self.model.prior_logit; present = obs >= 0
            dep0 = design_effect(adj, present)[:, None]
            n = present.sum(1)[:, None]; extra = (adj & present[:, None]).sum(2)
            dep1 = (dep0 * n + 2 * extra) / (n + 1)
            base = p + (base - p) / (1 + self.discount * dep0)
            post = p + (post - p) / (1 + self.discount * dep1[..., None])
        return dvi(base, post, pred, self.platt)


@dataclass
class Trajectory:
    """Per step (n, K+1), step 0 being the empty state. order is -1 after exhaustion."""
    q: np.ndarray; gates: np.ndarray; mandatory: np.ndarray; cost: np.ndarray
    n_ben: np.ndarray; n_ben_components: np.ndarray; order: np.ndarray; fallback: np.ndarray; length: np.ndarray


def investigate(batch, decision_view: RiskView, selection: str, budget: float, select_view: RiskView | None = None) -> Trajectory:
    """Runs to budget exhaustion. Thresholds only decide where a path is cut, so one
    path serves every tau_D (see resolve)."""
    if selection not in SELECTION: raise ValueError(f"unknown selection {selection!r}")
    if budget < batch.cost[list(ANCHORS)].sum(): raise ValueError("budget cannot cover the mandatory anchors")
    sv = select_view or decision_view
    n, Q = batch.outcome.shape; rows = np.arange(n)
    obs = np.full((n, Q), -1); spent = np.zeros(n); length = np.zeros(n, int)
    rec = {k: [] for k in ("q", "gates", "mandatory", "cost", "n_ben", "n_ben_components", "order", "fallback")}
    fixed_rank = np.arange(Q); cheap_rank = batch.cost * 1000 + np.arange(Q)

    def snapshot():
        st = decision_view.state(batch, obs)
        # Component count for the audit always uses the deployable rule, so it means the same in every arm.
        lab = component_labels(adjacency(batch.meta, "id_first", 0.25, id_known=obs >= 0), obs >= 0)
        k = composition(lab, obs)
        rec["q"].append(apply_platt(decision_view.platt, st[2])); rec["gates"].append(closure_gates(obs))
        rec["mandatory"].append(mandatory_escalation(obs)); rec["cost"].append(spent.copy())
        rec["n_ben"].append((obs == BEN).sum(1)); rec["n_ben_components"].append(((k[..., BEN] > 0) & (k[..., MAL] == 0)).sum(1))
        return st

    st = snapshot()
    for step in range(Q):
        feasible = (obs < 0) & (batch.cost[None] <= (budget - spent)[:, None] + 1e-9)
        if step < len(ANCHORS):
            feasible &= np.arange(Q)[None] == ANCHORS[step]
        live = feasible.any(1)
        if not live.any(): break
        fb = np.zeros(n, bool)
        if step < len(ANCHORS) or selection == "fixed": score = np.broadcast_to(-fixed_rank, (n, Q)).astype(float)
        elif selection == "cheapest": score = np.broadcast_to(-cheap_rank, (n, Q)).astype(float)
        else:
            if selection == "information":            # risk-based heuristic: ignores cost and dependence
                adj, lab, _ = sv.state(batch, obs) if sv is not decision_view else st
                gross, eig = sv.candidate_values(batch, obs, np.zeros_like(adj), lab); score = eig
            else:
                adj, lab, _ = sv.state(batch, obs) if sv is not decision_view else st
                gross, eig = sv.candidate_values(batch, obs, adj, lab)
                g = np.where(feasible, gross, -np.inf)
                fb = live & (g.max(1) <= 1e-9)         # no single query can change the decision
                score = np.where(fb[:, None], eig, gross) / batch.cost[None]
            score = score - 1e-9 * np.arange(Q)        # deterministic ties
        pick = np.where(feasible, score, -np.inf).argmax(1)
        obs[rows[live], pick[live]] = batch.outcome[rows[live], pick[live]]
        spent = spent + np.where(live, batch.cost[pick], 0.0); length += live
        rec["order"].append(np.where(live, pick, -1)); rec["fallback"].append(fb)
        st = snapshot()
    return Trajectory(*(np.stack(rec[k], 1) for k in ("q", "gates", "mandatory", "cost", "n_ben", "n_ben_components", "order", "fallback")), length)


def resolve(tr: Trajectory, tau_d: float = TAU_D, tau_e: float = TAU_E, use_gates: bool = True, min_benign_components: int = 0) -> dict:
    """Cut each path at its first terminal decision, never before the anchors are in."""
    n, K = tr.q.shape; k0 = len(ANCHORS)
    exhausted = np.arange(K)[None] >= tr.length[:, None]
    gates = (tr.gates if use_gates else np.ones_like(tr.gates)) & (tr.n_ben_components >= min_benign_components)
    d = decide(tr.q, gates, tr.mandatory, exhausted, tau_d, tau_e)
    d[:, :k0] = CONTINUE
    stop = (d != CONTINUE).argmax(1); r = np.arange(n)
    return {"decision": d[r, stop], "stop": stop, "cost": tr.cost[r, stop], "queries": np.minimum(stop, tr.length),
            "q": tr.q[r, stop], "dismissed": d[r, stop] == DISMISS, "n_ben": tr.n_ben[r, stop]}


def observations_at(batch, tr: Trajectory, stop: np.ndarray) -> np.ndarray:
    """Rebuild the evidence held at the stopping step, for the audit."""
    n = len(batch); obs = np.full(batch.outcome.shape, -1)
    for k in range(tr.order.shape[1]):
        r = np.flatnonzero((k < stop) & (tr.order[:, k] >= 0)); a = tr.order[r, k]
        if (obs[r, a] >= 0).any(): raise RuntimeError("duplicate query")
        obs[r, a] = batch.outcome[r, a]
    return obs
