"""Replay of the public AIT Alert Data Set as query-able telemetry.

An index alert opens a case. Eighteen queries (3 detectors x 2 scopes x 3
windows) are answered from the archive with the index alert removed:
  EMPTY          no record returned
  MALICIOUS_IND  at least one returned signature is suspicious
  BENIGN_CORROB  records returned, none suspicious
A signature is suspicious when its alert rate inside attack phases is at least
`ratio` times its rate outside them ON TRAINING SCENARIOS ONLY, or when it was
never seen in training. ERROR cannot occur in an archive replay.
Labels are time-based, as published: a case is an attack if its index alert
falls inside an attack phase, so some routine alerts inside phases carry label 1.
"""
from __future__ import annotations
import csv, json, re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from .evidence import MAL, BEN, EMP

DETECTORS = ("wazuh", "suricata", "aminer")
SCOPES = ("host", "all")
WINDOW_NAMES = ("before", "around", "after")
QUERIES = [(d, s, w) for d in range(3) for s in range(2) for w in range(3)]
UTC = timezone.utc
_MON = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}


def log_time(text: str, year: int = 2022):
    """Timestamp of a raw log line; None when no known format matches."""
    m = re.search(r"audit\((\d{9,10}(?:\.\d+)?)", text)
    if m: return float(m[1])
    m = re.search(r"\[(\d{2})/(\w{3})/(\d{4}):(\d{2}):(\d{2}):(\d{2})", text)
    if m and m[2] in _MON: return datetime(int(m[3]), _MON[m[2]], *map(int, (m[1], m[4], m[5], m[6])), tzinfo=UTC).timestamp()
    m = re.search(r"\[\w{3} (\w{3}) +(\d{1,2}) (\d{2}):(\d{2}):(\d{2})(?:\.\d+)? (\d{4})\]", text)
    if m and m[1] in _MON: return datetime(int(m[6]), _MON[m[1]], *map(int, (m[2], m[3], m[4], m[5])), tzinfo=UTC).timestamp()
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})", text)
    if m: return datetime(*map(int, m.groups()), tzinfo=UTC).timestamp()
    m = re.search(r"(\d{2})/(\d{2})/(\d{4})-(\d{2}):(\d{2}):(\d{2})", text)
    if m: return datetime(int(m[3]), int(m[1]), *map(int, (m[2], m[4], m[5], m[6])), tzinfo=UTC).timestamp()
    m = re.search(r"\b(\w{3}) +(\d{1,2}) (\d{2}):(\d{2}):(\d{2})", text)
    if m and m[1] in _MON: return datetime(year, _MON[m[1]], *map(int, m.groups()[1:]), tzinfo=UTC).timestamp()
    m = re.search(r"\b(1[56]\d{8})(?:\.\d+)?\b", text)
    return float(m[1]) if m else None


def parse_record(j: dict, aminer: bool):
    """(time, host, detector, signature), or None if unusable."""
    j = j.get("_source", j)
    if aminer:
        return float(j["LogData"]["DetectionTimestamp"][-1]), str(j["AMiner"]["ID"]), 2, "A:" + str(j["AnalysisComponent"]["AnalysisComponentName"])
    desc = str(j["rule"]["description"])
    if "The average number" in desc or "The average number" in str(j.get("full_log", "")): return None   # excluded by the data set's authors
    raw = (j.get("data") or {}).get("timestamp") or (j.get("predecoder") or {}).get("timestamp") or j.get("full_log") or ""
    t = log_time(str(raw))
    if t is None: return None
    sur = desc.startswith("Suricata: ")
    return t, str(j["agent"].get("ip") or j["agent"].get("name")), int(sur), ("S:" if sur else "W:") + desc


def parse_scenario(folder, scenario: str) -> dict:
    """Stream both JSON-lines files. Fails loudly if more than 2% of records are unusable."""
    t, h, d, s = [], [], [], []; bad = total = 0; found = 0
    for kind in ("wazuh", "aminer"):
        hits = sorted(Path(folder).rglob(f"{scenario}_{kind}.json"))
        if not hits: continue
        found += 1
        with open(hits[0], encoding="utf-8", errors="replace") as f:
            for line in f:
                if not line.strip(): continue
                total += 1
                try: r = parse_record(json.loads(line), kind == "aminer")
                except (KeyError, ValueError, TypeError, IndexError): r = None; bad += 1
                if r is None: continue
                t.append(r[0]); h.append(r[1]); d.append(r[2]); s.append(r[3])
    if found < 2: raise FileNotFoundError(f"{scenario}_wazuh.json and {scenario}_aminer.json were not both found under {folder}")
    if bad > .02 * total: raise ValueError(f"{scenario}: {bad} of {total} records did not match the expected format")
    hosts, hi = np.unique(np.array(h), return_inverse=True); o = np.argsort(np.array(t), kind="stable")
    return {"t": np.array(t)[o], "host": hi[o].astype(np.int32), "det": np.array(d, np.int8)[o], "sig": np.array(s, object)[o], "n_total": total, "n_bad": bad, "n_hosts": len(hosts)}


def load_phases(labels_csv, fallback_json) -> tuple[dict, str]:
    """Attack phases from labels.csv when it can be read unambiguously, else the published fallback."""
    fb = json.loads(Path(fallback_json).read_text())["phases"]
    if labels_csv and Path(labels_csv).exists():
        def tm(x):
            try: v = float(x); return v if v > 1e8 else None
            except ValueError: return log_time(x)
        out = {}
        with open(labels_csv, newline="") as f:
            for row in csv.reader(f):
                name = [c for c in row if c.strip() in fb]; times = [v for v in map(tm, row) if v]
                text = [c.strip() for c in row if c.strip() not in fb and tm(c) is None and c.strip()]
                if name and len(times) == 2 and text and not text[0].startswith("false_positive"): out.setdefault(name[0].strip(), {})[text[0]] = [min(times), max(times)]
        if set(out) == set(fb): return out, "labels.csv"
    return fb, "published fallback (configs/ait_attack_phases.json)"


def in_phase(t, phases, guard=0.0):
    """Phase index per time, -1 outside every phase."""
    out = np.full(len(t), -1)
    for i, (a, b) in enumerate(phases.values()): out[(t >= a - guard) & (t <= b + guard) & (out < 0)] = i
    return out


def coded(d):
    """(names, integer code per alert); strings are compared once per scenario, not once per use."""
    if "code" not in d: d["names"], d["code"] = np.unique(d["sig"].astype(str), return_inverse=True)
    return d["names"], d["code"]


def suspicious_signatures(scens: list[dict], phases: list[dict], ratio: float) -> tuple[set, set]:
    """(suspicious, seen) from training scenarios."""
    A, B, ta, tb = {}, {}, 0.0, 0.0
    for d, p in zip(scens, phases):
        inside = in_phase(d["t"], p) >= 0; dur = sum(b - a for a, b in p.values()); ta += dur; tb += max(d["t"].max() - d["t"].min() - dur, 1.0)
        names, code = coded(d)
        for tgt, m in ((A, inside), (B, ~inside)):
            for k, v in zip(names, np.bincount(code[m], minlength=len(names))):
                if v: tgt[k] = tgt.get(k, 0) + int(v)
    seen = set(A) | set(B); return {k for k in seen if (A.get(k, 0) + .5) / ta >= ratio * (B.get(k, 0) + .5) / tb}, seen


def sample_cases(d, phases, n_attack, n_benign, guard, rng):
    """Index alerts, thinned so one burst cannot fill the sample: one per signature,
    host and minute inside phases; one per signature, host and ten minutes outside."""
    ph = in_phase(d["t"], phases); near = in_phase(d["t"], phases, guard); code = coded(d)[1]
    def thin(idx, w):
        key = np.stack([code[idx], d["host"][idx], (d["t"][idx] // w).astype(np.int64)], 1)
        return idx[np.unique(key, axis=0, return_index=True)[1]]
    a = thin(np.flatnonzero(ph >= 0), 60); b = thin(np.flatnonzero(near < 0), 600); pick = []
    groups = [a[ph[a] == k] for k in np.unique(ph[a])]; left = n_attack       # equal share per phase, unused share passed on
    for i, g in enumerate(sorted(groups, key=len)):
        k = min(len(g), left // (len(groups) - i)); pick.append(rng.choice(g, k, replace=False)); left -= k
    pick.append(rng.choice(b, min(n_benign, len(b)), replace=False)); idx = np.concatenate(pick).astype(int)
    return idx, (ph[idx] >= 0).astype(int)


class Index:
    """Counts records and suspicious records for any detector, scope and window."""
    def __init__(self, d, flag):
        self.t0 = d["t"].min(); self.K = 1e8; self.tab = {}
        for det in range(3):
            m = d["det"] == det; t, h, f = d["t"][m] - self.t0, d["host"][m], flag[m]
            for s, key in ((0, h * self.K + t), (1, t)):
                o = np.argsort(key, kind="stable"); self.tab[det, s] = (key[o], np.r_[0, np.cumsum(f[o])])

    def count(self, det, scope, host, lo, hi):
        k, c = self.tab[det, scope]; off = host * self.K if scope == 0 else 0.0
        a, b = np.searchsorted(k, off + lo - self.t0, "left"), np.searchsorted(k, off + hi - self.t0, "left"); b = np.maximum(a, b)
        return b - a, c[b] - c[a]


@dataclass
class Cases:
    y: np.ndarray; outcome: np.ndarray; host: np.ndarray; centre: np.ndarray; half: np.ndarray; source: np.ndarray; shared: np.ndarray

    def adjacency(self, policy: str, iou: float = .25):
        from .provenance import Metadata, adjacency
        et = adjacency(Metadata(self.host, self.centre, self.half, self.source, np.full_like(self.host, -1)), "entity_time", iou)
        a = {"shared_record": self.shared, "entity_time": et, "union": self.shared | et, "none": np.zeros_like(self.shared)}[policy].copy()
        a[:, np.arange(len(QUERIES)), np.arange(len(QUERIES))] = False; return a


def build_cases(d, idx, y, suspicious, seen, windows) -> Cases:
    u, inv = coded(d)
    flag = np.array([(k in suspicious) or (k not in seen) for k in u])[inv]; ix = Index(d, flag.astype(int))
    t, h, det, fl = d["t"][idx], d["host"][idx], d["det"][idx], flag[idx]; n, Q = len(idx), len(QUERIES); W = [windows[w] for w in WINDOW_NAMES]
    out = np.zeros((n, Q), int)
    for j, (q, s, w) in enumerate(QUERIES):
        lo, hi = W[w]; c, f = ix.count(q, s, h, t + lo, t + hi); own = (det == q) & (lo <= 0 < hi)     # half-open window; the index alert never answers its own case
        c, f = c - own, f - (own & fl); out[:, j] = np.where(c <= 0, EMP, np.where(f > 0, MAL, BEN))
    shared = np.zeros((n, Q, Q), bool)
    for i, (qi, si, wi) in enumerate(QUERIES):
        for j, (qj, sj, wj) in enumerate(QUERIES):
            if j <= i or qi != qj: continue
            lo, hi = max(W[wi][0], W[wj][0]), min(W[wi][1], W[wj][1])
            if hi <= lo: continue
            c, _ = ix.count(qi, min(si, sj), h, t + lo, t + hi); shared[:, i, j] = shared[:, j, i] = (c - ((det == qi) & (lo <= 0 < hi))) > 0
    cen = np.stack([t + (W[w][0] + W[w][1]) / 2 for _, _, w in QUERIES], 1); half = np.tile([(W[w][1] - W[w][0]) / 2 for _, _, w in QUERIES], (n, 1))
    host = np.stack([h if s == 0 else np.full(n, -1) for _, s, _ in QUERIES], 1)
    return Cases(y, out, host, cen, half, np.tile([q for q, _, _ in QUERIES], (n, 1)), shared)
