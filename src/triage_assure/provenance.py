"""Declared edge rules for the provenance graph.

Only observable metadata is used, except by policy 'true', which reads the
simulator's latent grouping and exists for validation and the oracle alone.
"""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np

DEPLOYABLE = ("none", "id_only", "entity_time", "id_first", "union", "same_host", "same_source", "time_overlap", "wide")


@dataclass
class Metadata:
    """Arrays of shape (n_alerts, n_queries). event_id is -1 where no id is visible."""
    host: np.ndarray
    centre: np.ndarray
    half: np.ndarray
    source: np.ndarray
    event_id: np.ndarray

    def subset(self, idx):
        return Metadata(*(getattr(self, f)[idx] for f in ("host", "centre", "half", "source", "event_id")))


def window_iou(centre: np.ndarray, half: np.ndarray) -> np.ndarray:
    lo, hi = centre - half, centre + half
    inter = np.minimum(hi[:, :, None], hi[:, None]) - np.maximum(lo[:, :, None], lo[:, None])
    union = np.maximum(hi[:, :, None], hi[:, None]) - np.minimum(lo[:, :, None], lo[:, None])
    return np.clip(inter, 0, None) / union


def adjacency(meta: Metadata, policy: str = "id_first", iou: float = 0.25,
              id_known: np.ndarray | None = None, true_group: np.ndarray | None = None) -> np.ndarray:
    """Symmetric boolean (n, Q, Q) edge array with a False diagonal.

    id_known masks event ids that have not been returned yet (unexecuted queries).
    id_first: if both ids are visible the edge is id equality; otherwise it falls
    back to same entity AND window IoU >= iou.
    """
    n, q = meta.host.shape
    if policy == "true":
        if true_group is None:
            raise ValueError("policy 'true' needs the latent grouping")
        a = true_group[:, :, None] == true_group[:, None]
    elif policy == "none":
        a = np.zeros((n, q, q), bool)
    elif policy == "same_host":
        a = meta.host[:, :, None] == meta.host[:, None]
    elif policy == "same_source":
        a = meta.source[:, :, None] == meta.source[:, None]
    elif policy in DEPLOYABLE:
        ids = meta.event_id if id_known is None else np.where(id_known, meta.event_id, -1)
        both = (ids[:, :, None] >= 0) & (ids[:, None] >= 0)
        same_id = both & (ids[:, :, None] == ids[:, None])
        if policy in ("time_overlap", "wide"):       # upper graphs for the robust bracket: windows touch on any host
            t = window_iou(meta.centre, meta.half) > 0
            a = (t | same_id) if policy == "wide" else t
            a = a.copy(); a[:, np.arange(q), np.arange(q)] = False; return a
        if policy == "id_only":
            a = same_id
        else:
            et = (meta.host[:, :, None] == meta.host[:, None]) & (window_iou(meta.centre, meta.half) >= max(iou, 1e-12))
            a = {"entity_time": et, "union": et | same_id, "id_first": np.where(both, same_id, et)}[policy]
    else:
        raise ValueError(f"unknown edge policy {policy!r}")
    a = a.copy()
    a[:, np.arange(q), np.arange(q)] = False
    return a
