"""Downloads the labelled alerts released with Uetz et al., 'Can Risk-Based Alerting Mitigate Cybersecurity Alert Fatigue?', arXiv:2609.02465."""
import hashlib, json, pathlib, sys, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "data/real_alerts"; URL = "https://raw.githubusercontent.com/962012d09b/cats/main/datasets/"; SUMS = json.loads((ROOT / "configs/real_alerts_sha256.json").read_text())
D.mkdir(parents=True, exist_ok=True)
for n, h in SUMS.items():
    f = D / n
    if not f.exists(): urllib.request.urlretrieve(URL + n, f)
    ok = hashlib.sha256(f.read_bytes()).hexdigest() == h; print(n, "ok" if ok else "CHECKSUM DIFFERS")
    if not ok: sys.exit(1)
