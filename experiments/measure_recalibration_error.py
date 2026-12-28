"""How far is the query value from coherent once the posterior is recalibrated (review item M-13)?
Without recalibration sum_o P(o) q'(o) = q exactly. After a Platt map g, the scheduler uses sum_o P(o) g(q'(o)), which differs from g(q)."""
import json, pathlib, sys
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from triage_assure import simulator as S
from triage_assure.baselines import Evidence
from triage_assure.calibration import apply_platt, fit_platt
from triage_assure.decision import optimal_loss
from triage_assure.decision_value import lookahead
from triage_assure.provenance import adjacency
from triage_assure.risk_model import fit_component
out = []
for rep in range(20):
    rng = np.random.default_rng([20270402, rep]); mk = lambda n, lo, hi: (lambda b: (b, Evidence.from_batch(b, S.random_investigation(b, lo, hi, rng))))(S.simulate(S.SimConfig(rho=.75, alpha=None), n, 20, rng)); _, t = mk(120, 4, 14); _, c = mk(60, 4, 14); m = fit_component(t.o, t.lab, t.y, t.tier); g = fit_platt(m.posterior_logit(c.o, c.lab, c.tier), c.y); b, e = mk(20, 2, 8); link = adjacency(b.meta, "id_first", .25, id_known=e.p); base, post, pred = lookahead(m, e.o, e.lab, e.tier, link); free = e.o < 0
    raw = lambda pl: (np.abs((pred * apply_platt(pl, post)).sum(-1) - apply_platt(pl, base))[free], (optimal_loss(apply_platt(pl, base)) - (pred * optimal_loss(apply_platt(pl, post))).sum(-1))[free]); a, (d, v) = raw((0., 1.)), raw(g); out.append([a[0].max(), a[1].min(), d.mean(), np.quantile(d, .99), d.max(), (v < -1e-9).mean(), min(v.min(), 0), g[0], g[1]])
o = np.array(out); r = {"replicates": len(o), "coherence_error_without_recalibration_max": o[:, 0].max(), "smallest_value_without_recalibration": o[:, 1].min(), "error_mean": o[:, 2].mean(), "error_p99": o[:, 3].mean(), "error_max": o[:, 4].max(), "share_of_negative_values": o[:, 5].mean(), "most_negative_value": o[:, 6].min(), "platt_slope_range": [o[:, 8].min(), o[:, 8].max()]}
(ROOT / "results/metrics/recalibration_error.json").write_text(json.dumps(r, indent=1)); print(json.dumps(r, indent=1))
