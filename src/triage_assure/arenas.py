"""Investigation arenas: one interface for simulated telemetry (true grouping known) and real alerts.

An investigator sees text and may ask questions. It never sees a label, the true grouping, or the outcome code. The arena records
queries and answers, so the certification engine works on what was really returned and not on what an investigator says about it.
"""
from __future__ import annotations
import numpy as np
from .evidence import BEN, EMP, ERR, MAL
from .llm_agent import Transcript, _num, det_name, minutes
from .real_alerts import CaseQueries, catalogue

SOURCES = ("endpoint", "network", "authentication", "dns", "cloud")
SAYS = {MAL: "a record with a suspicious indicator", BEN: "a record of known, approved activity", EMP: "no record", ERR: "the query failed; nothing is known"}


class SimArena:
    """One simulated alert with 16 possible questions. Asking the same question again returns the same answer and adds nothing."""
    kind = "sim"
    def __init__(self, batch, i): self.b, self.i = batch, i; self.asked, self.lines, self.calls = [], [], 0
    def candidates(self): return list(range(self.b.outcome.shape[1]))
    def _place(self, k): m = self.b.meta; i = self.i; return f"source {SOURCES[m.source[i, k]]}, host H{m.host[i, k]}, {m.centre[i, k] - m.half[i, k]:.0f} to {m.centre[i, k] + m.half[i, k]:.0f} min"
    def intro(self): return "\n".join([f"Index alert A{self.i}: suspicious activity reported in the last four hours.", "Questions you can ask, each about one place and time:", *[f"  {k + 1}. {self._place(k)}" for k in self.candidates()]])
    def how(self): return '{"action": "query", "id": <1 to 16>}'
    def parse(self, x):
        k = _num(x.get("id")); return int(k) - 1 if k is not None and k == int(k) and 1 <= k <= 16 else None
    def outcome(self, k): return int(self.b.outcome[self.i, k])
    def ask(self, k):
        self.calls += 1; o = self.outcome(k); e = self.b.meta.event_id[self.i, k]; again = k in self.asked; self.asked += [] if again else [k]
        t = f"Answer {self.calls} (question {k + 1}, {self._place(k)}): {SAYS[o]}" + (f", event E{e}" if e >= 0 and o in (MAL, BEN) else "") + "."; self.lines.append(t); return t
    def outcomes(self): return [self.outcome(k) for k in self.asked]
    def overlaps(self, k, j): m = self.b.meta; i = self.i; return abs(m.centre[i, k] - m.centre[i, j]) <= m.half[i, k] + m.half[i, j]
    def groups(self, k): return {int(self.b.latent["group"][self.i, k])}
    def seen_groups(self): return [self.groups(k) for k in self.asked]
    @property
    def y(self): return int(self.b.y[self.i])
    def observation(self): o = np.full(self.b.outcome.shape[1], -1); o[self.asked] = self.b.outcome[self.i, self.asked]; return o


class RealArena:
    """One index alert from the public data. A question names a detector, a scope and a window; the raw events in the answer define repetition."""
    kind = "real"
    def __init__(self, env, i, windows, shown=8): self.t = Transcript(CaseQueries(env, i), False, shown); self.w = windows; self.asked, self.lines, self.calls = [], [], 0; self.i = i
    def candidates(self): return catalogue(self.t.e, self.w)
    def intro(self): return self.t.index_alert() + "\nYou can ask about alerts within 30 minutes of the index alert."
    def how(self): return f'{{"action": "query", "detector": one of [{", ".join(det_name(d) for d in self.t.e.detectors)}], "scope": "related" or "all", "from_min": <-30 to 30>, "to_min": <-30 to 30>}}'
    def parse(self, x):
        names = [det_name(d) for d in self.t.e.detectors]; lo, hi = _num(x.get("from_min")), _num(x.get("to_min"))
        if x.get("detector") not in names or x.get("scope") not in ("related", "all") or lo is None or hi is None or not -30 <= lo < hi <= 30: return None
        return names.index(x["detector"]), int(x["scope"] == "all"), 60 * lo, 60 * hi
    def outcome(self, q): return int(self.t.c.ask(q)[0])
    def ask(self, q): self.calls += 1; self.asked.append(q); s = self.t.add(q); self.lines.append(s); return s
    def outcomes(self): return [a[0] for a in self.t.a]
    def overlaps(self, q, r): return min(q[3], r[3]) >= max(q[2], r[2])
    def groups(self, q): return set(self.t.c.ask(q)[1])
    def seen_groups(self): return [set(a[1]) for a in self.t.a]
    @property
    def y(self): return int(self.t.e.y[self.i])
    def item(self): return self.t.q, self.t.a, self.y


def measures(a):
    """Description of one finished investigation. `no_new`: answers with a result whose activities (simulated) or raw events (real) were all seen before."""
    seen, dup, hit = set(), 0, 0
    for o, g in zip(a.outcomes(), a.seen_groups()):
        if o in (MAL, BEN): hit += 1; dup += g <= seen; seen |= g
    o = a.outcomes(); return {"queries": a.calls, "answers_with_result": hit, "no_new": dup, "empty": sum(x == EMP for x in o), "malicious": sum(x == MAL for x in o), "benign": sum(x == BEN for x in o), "distinct_benign": len(set().union(*[g for x, g in zip(o, a.seen_groups()) if x == BEN], set())) if a.kind == "sim" else sum(1 for _ in _benign_blocks(a))}


def _benign_blocks(a):
    """Benign answers that bring at least one new raw event."""
    seen = set()
    for o, g in zip(a.outcomes(), a.seen_groups()):
        if o == BEN and not g <= seen: yield g
        seen |= g
