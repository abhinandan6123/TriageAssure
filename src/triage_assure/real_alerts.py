"""Real, labelled alerts as query-able telemetry (AIT-ADS, APT29, DEDALE, SOCBED; normalised by the CATS project).

A query names a detector, a scope (records that share an entity with the index
alert, or all records) and a time window. It returns a set of underlying events.
Alerts raised by several rules on one raw event count as one event, so repeated
evidence is recognised by what was returned and not by how it was asked for.
"""
from __future__ import annotations
import json, zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import numpy as np
from .evidence import BEN, EMP, MAL


def _epoch(s): return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def event_key(r, kind):
    """Identity of the raw event behind an alert."""
    f, a = r["features"], r["full_alert"]
    if kind == "sigma":
        e = a.get("event", a); w = e.get("winlog", {}) if isinstance(e, dict) else {}; rid = w.get("record_id")
        return ("win", f.get("hostname"), w.get("channel") or w.get("provider_name"), rid) if rid is not None else ("raw", f.get("hostname"), f["timestamp"], str(e.get("message", ""))[:300] if isinstance(e, dict) else "")
    if kind == "suricata":
        d = a.get("data", a); flow = d.get("flow_id") or a.get("flow_id"); return ("flow", flow) if flow else ("5t", f.get("source_ip"), f.get("source_port"), f.get("destination_ip"), f.get("destination_port"), f["timestamp"][:19])
    return ("log", f.get("hostname"), f["timestamp"], str(a.get("full_log", ""))[:300])


@dataclass
class Environment:
    name: str; t: np.ndarray; det: np.ndarray; high: np.ndarray; y: np.ndarray; ev: np.ndarray; ent: list; host: np.ndarray; rule: np.ndarray; detectors: list


def load_environment(folder, name, files, cfg) -> Environment:
    T, D, H, Y, E, N, O, R = [], [], [], [], [], [], [], []; short = lambda h: h.split(".")[0].lower() if h and not h[0].isdigit() else h
    for di, fn in enumerate(files):
        kind = next(k for k in ("sigma", "suricata", "wazuh") if fn.endswith(k)); z = zipfile.ZipFile(next(Path(folder).rglob(f"{fn}.zip")))
        with z.open(next(i for i in z.namelist() if i.endswith(f"{fn}.jsonl"))) as fh:
            for line in fh:
                if not line.strip(): continue
                r = json.loads(line); lab = r["metadata"]["misuse"]
                if lab not in (True, False, "yes", "no"): continue            # labels the publishers could not decide
                f = r["features"]; lv = str(f.get("rule_level")).lower(); m = cfg["malicious_indication"]
                T.append(_epoch(f["timestamp"])); D.append(di); Y.append(lab in (True, "yes")); H.append(int(lv) >= m["wazuh_min_level"] if kind == "wazuh" else lv in m[kind]); E.append(event_key(r, kind))
                e = {x for x in (short(f.get("hostname")), f.get("source_ip"), f.get("destination_ip")) if x}; N.append(e); O.append(short(f.get("hostname")) or f.get("destination_ip") or "?"); R.append(str(f.get("rule_name")))
    o = np.argsort(np.array(T), kind="stable"); ids = {k: i for i, k in enumerate(dict.fromkeys(E))}
    return Environment(name, np.array(T)[o], np.array(D)[o], np.array(H)[o], np.array(Y, int)[o], np.array([ids[k] for k in E])[o], [N[i] for i in o], np.array(O, object)[o], np.array(R, object)[o], files)


def sample_cases(env, per_attack, rng):
    """One case per rule, host and minute, so that one burst cannot fill the sample."""
    seen, pick = set(), []
    for i in range(len(env.t)):
        k = (env.rule[i], env.host[i], int(env.t[i] // 60), env.y[i])
        if k not in seen: seen.add(k); pick.append(i)
    pick = np.array(pick); a, b = pick[env.y[pick] == 1], pick[env.y[pick] == 0]; b = rng.choice(b, min(len(b), per_attack * len(a)), replace=False); return np.sort(np.r_[a, b])


class CaseQueries:
    """Answers queries for one index alert, which is itself never returned, nor is any alert on its raw event."""
    def __init__(self, env, i):
        self.env, self.i, self.t0 = env, i, env.t[i]; self.ent = env.ent[i]; self.cache = {}
    def ask(self, q):
        """q = (detector, scope, lo, hi) -> (outcome, set of raw events)."""
        if q not in self.cache:
            e = self.env; a, b = np.searchsorted(e.t, [self.t0 + q[2], self.t0 + q[3]]); j = np.arange(a, b); j = j[(e.det[j] == q[0]) & (e.ev[j] != e.ev[self.i])]
            if q[1] == 0: j = np.array([k for k in j if e.ent[k] & self.ent], int)
            self.cache[q] = (EMP if len(j) == 0 else MAL if e.high[j].any() else BEN, frozenset(e.ev[j].tolist()))
        return self.cache[q]


def catalogue(env, windows): return [(d, s, float(lo), float(hi)) for d in range(len(env.detectors)) for s in (0, 1) for lo, hi in windows]


def graphs(qs, ans, iou, gap):
    """(best, certain, upper) edges. Certain: a common raw event, or the same question asked again.
    Upper: also any two windows that touch or lie within `gap` seconds of each other."""
    n = len(qs); C = np.zeros((n, n), bool); U = np.zeros((n, n), bool)
    for i in range(n):
        for j in range(i):
            a, b = qs[i], qs[j]; inter = min(a[3], b[3]) - max(a[2], b[2]); span = max(a[3], b[3]) - min(a[2], b[2]); same = a[:2] == b[:2] and inter / span >= iou
            C[i, j] = C[j, i] = same or bool(ans[i][1] & ans[j][1]); U[i, j] = U[j, i] = C[i, j] or inter >= -gap
    return C, C, U


def repeat_query(case, qs, ans, jitter, rng, tries=20):
    """Re-ask an earlier question with a shifted window, keeping only repeats that return no new raw event.
    Returns None when no such repeat was found."""
    seen = frozenset().union(*[a[1] for a in ans])
    for _ in range(tries):
        d, s, lo, hi = qs[rng.integers(len(qs))]; L = hi - lo; u = rng.uniform(-jitter, jitter, 2) * L; q = (d, s, lo + u[0], hi + u[1])
        if q[3] <= q[2]: continue
        r = case.ask(q)
        if r[1] <= seen: return q, r
    return None
