"""Experiment 13b (added after Experiment 13 was frozen, see DEVIATIONS.md): attacks whose evidence is spread over MORE activities than benign evidence, the direction in which Theorem 2 fails."""
import sys, pathlib
import numpy as np, pandas as pd
from run_experiment11 import CFG, PER, TAU, ROOT, Certificate, AuditCertificate, Evidence, Fit, S, X, cell, decide, look, seeded
SCEN = {"S8 attacks more diverse (alpha 4 against 0.5)": (.5, 4.), "S9 attacks slightly more diverse (alpha 2 against 1)": (1., 2.), "S10 equal diversity (alpha 1)": (1., 1.)}


def allowance(attack, benign, n, errors):
    """gamma per alert and eta for alpha_attack >= alpha_benign. The recursion does not see blocks that hold only errors, so eta is added once per error: |H| <= blocks seen + errors."""
    eta = np.log(attack / benign); c = np.r_[0, np.cumsum(np.log((benign + np.arange(n.max())) / (attack + np.arange(n.max()))))]; return c[n] + eta * errors, float(eta)


def run(job):
    rep = job[1]; rng = seeded("e13b", rep); F = Fit(.75, "copy", rng); rows = []
    for s, al in SCEN.items():
        b = X.generate(CFG["campaigns"]["test"], PER, rng, alpha=al, rho=.75); e = Evidence.from_batch(b, look(b, rng)); V = F.all(e); gam, eta = allowance(al[1], al[0], e.p.sum(1), (e.o == 3).sum(1)); B = {"M0": (F.m0(e), 0), "RCC": (V[0], 0), "RCC+": (V.max(0), 0), "AP-RDC": (V.max(0), 1), "COARSE+budget": (F.coarse(e), 1), "AP-RDC, threat allowance": (Certificate(F.models, gamma=gam, eta=eta).bound(e), 1)}
        for n, (x, bud) in B.items():
            d = decide(x, e, bud); u = AuditCertificate(TAU); t = 0
            for v in e.y[d]:
                if u.update(int(v)): t = u.n; break
            rows.append({"scenario": s, "replicate": rep, "method": n, **cell(d, e.y), "released_after": t})
    return rows


def jobs(): return [("e13b", k) for k in range(CFG["experiment13"]["replicates"])]
def collect(res, out): pd.DataFrame([x for a in res for x in a]).to_csv(out / "exp13b_diverse_attacks.csv", index=False)
