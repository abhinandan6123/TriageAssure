"""Writes FAKE alerts in the AIT-ADS file format, to test the pipeline only. Its results mean nothing and are never reported."""
import json, pathlib
from datetime import datetime, timezone
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]


def write(folder, n_benign=2500, n_attack=60, seed=0):
    folder = pathlib.Path(folder); folder.mkdir(parents=True, exist_ok=True); ph = json.loads((ROOT / "configs/ait_attack_phases.json").read_text())["phases"]; r = np.random.default_rng(seed)
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f+0000"); sysl = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%b %d %H:%M:%S")
    apache = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime('1.2.3.4 - - [%d/%b/%Y:%H:%M:%S +0000] "GET / HTTP/1.1" 200 1')
    rows = ["scenario,attack,start,end"]
    for sc, p in ph.items():
        t0 = min(a for a, _ in p.values()) - 86400; t1 = max(b for _, b in p.values()) + 3600; W, A = [], []
        ev = [(r.uniform(t0, t1), 0) for _ in range(n_benign)] + [(r.uniform(a, max(b, a + 1)), 1) for a, b in p.values() for _ in range(n_attack)]
        for t, y in ev:
            ip = f"10.0.0.{r.integers(1, 6)}"; k = r.integers(4); bad = r.random() < (.6 if y else .05); name = f"{'odd' if bad else 'routine'} {r.integers(4)}"
            if k == 0: W.append({"rule": {"description": f"Suricata: Alert - {name}"}, "agent": {"ip": ip}, "data": {"timestamp": iso(t)}})
            elif k == 1: W.append({"rule": {"description": name}, "agent": {"ip": ip}, "predecoder": {"timestamp": sysl(t)}, "full_log": "x"})
            elif k == 2: W.append({"rule": {"description": name}, "agent": {"ip": ip}, "location": "/var/log/apache2/x-access.log", "full_log": apache(t)})
            else: A.append({"LogData": {"DetectionTimestamp": [t], "RawLogData": ["x"], "LogResources": ["/var/log/audit/audit.log"]}, "AnalysisComponent": {"AnalysisComponentName": name}, "AMiner": {"ID": ip}})
        for n, L in (("wazuh", W), ("aminer", A)): (folder / f"{sc}_{n}.json").write_text("\n".join(map(json.dumps, L)))
        rows += [f"{sc},{k},{a},{b}" for k, (a, b) in p.items()]
    (folder / "labels.csv").write_text("\n".join(rows)); return folder
