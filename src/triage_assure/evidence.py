"""Typed evidence. EMPTY and ERROR are never treated as BENIGN_CORROB anywhere in the package."""
from __future__ import annotations
from dataclasses import dataclass
from enum import IntEnum
from typing import Optional


class Outcome(IntEnum):
    MALICIOUS_IND = 0
    BENIGN_CORROB = 1
    EMPTY = 2
    ERROR = 3


NOT_EXECUTED = -1
MAL, BEN, EMP, ERR = (int(o) for o in Outcome)


@dataclass(frozen=True)
class Observation:
    """e_i = (s_i, q_i, o_i, p_i, c_i, t_i)."""
    source: str
    query_id: int
    outcome: Outcome
    entity: str
    t_start: float
    t_end: float
    event_id: Optional[str] = None  # provenance; only a returned record can carry one

    def __post_init__(self) -> None:
        if self.t_end <= self.t_start:
            raise ValueError("t_end must be after t_start")
        if not isinstance(self.outcome, Outcome):
            raise TypeError("outcome must be an Outcome")
        if self.outcome in (Outcome.EMPTY, Outcome.ERROR) and self.event_id is not None:
            raise ValueError("EMPTY/ERROR returned no record, so it cannot carry an event id")

    @property
    def supports_benign(self) -> bool:
        return self.outcome is Outcome.BENIGN_CORROB
