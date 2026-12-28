"""Experiment 2: paired scheduler comparison. Full trajectories are run to budget exhaustion and cut post hoc at each tau_D."""
import sys, json, pathlib, zlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from triage_assure import simulator as S, risk_model as R, metrics as M
from triage_assure.provenance import adjacency
from triage_assure.connected_components import component_labels
from triage_assure.calibration import fit_platt
from triage_assure.scheduler import RiskView, investigate, resolve, observations_at
from triage_assure.safety_gates import audit_violations
CFG = json.loads((ROOT / "configs/experiment2.json").read_text()); OUT = ROOT / "results/metrics"
g = CFG["tau_D_sweep_for_matched_comparison"]; TAUS = np.unique(np.r_[np.geomspace(g["min"], g["max"], g["n"]), CFG["tau_D"]])
# arm -> (risk view used for decisions, selection rule, view used for selection)
ARMS = {f"{v}-{s}": (v, s, None) for v in ("blind", "aggregate", "component") for s in ("fixed", "cheapest", "information", "dvi")}
ARMS["hybrid"] = ("component", "dvi", "blind"); ARMS["oracle"] = ("oracle", "dvi", None)


def run(job):
    rho, rep = job; rng = np.random.default_rng(zlib.crc32(repr((CFG["seed"], rho, rep)).encode()))
    cfg = S.SimConfig(rho=rho, single_tier=False, p_id_visible=CFG["simulator"]["p_id_visible"]); m = CFG["alerts_per_campaign"]; pol, io = CFG["edge_policy"], CFG["iou"]
    def draw(k):
        b = S.simulate(cfg, CFG["campaigns"][k], m, rng); o = S.random_investigation(b, 2, 14, rng); return b, o   # random order: ignorable
    tr, o = draw("train"); p = o >= 0; adj = adjacency(tr.meta, pol, io, id_known=p); lab = component_labels(adj, p)
    bl = R.fit_blind(o, tr.y, tr.tier); cc = R.fit_component(o, lab, tr.y, tr.tier); alone = np.where(p, np.arange(16)[None], -1)
    disc = R.fit_aggregate_discount(bl.llr(o, alone, tr.tier), R.design_effect(adj, p), tr.y, bl.prior_logit)
    V = {"blind": RiskView("blind", bl, "none"), "aggregate": RiskView("aggregate", bl, pol, io, discount=disc), "component": RiskView("component", cc, pol, io), "oracle": RiskView("oracle", R.oracle_model(cfg), "true")}
    ca, oc = draw("calibration")
    for k in ("blind", "aggregate", "component"): V[k].platt = fit_platt(V[k].state(ca, oc)[2], ca.y)
    te = S.simulate(cfg, CFG["campaigns"]["test"], m, rng); rows, sweep, alerts, log = [], [], [], []
    for B in CFG["budgets"]:
        for arm, (v, s, sel) in ARMS.items():
            t = investigate(te, V[v], s, B, V[sel] if sel else None); r = resolve(t); ob = observations_at(te, t, r["stop"]); y = te.y
            used = np.arange(t.order.shape[1])[None] < r["stop"][:, None]; post = used & (np.arange(t.order.shape[1])[None] >= 2)
            ug = resolve(t, use_gates=False); two = resolve(t, min_benign_components=2)
            rows.append({"rho": rho, "replicate": rep, "budget": B, "arm": arm, **M.triage_metrics(r["dismissed"], y, r["cost"], r["queries"]),
                         "brier_at_stop": M.brier(r["q"], y), "ece_at_stop": M.ece(r["q"], y), "gate_violations": int(audit_violations(ob, r["dismissed"]).sum()),
                         "attacks": int(y.sum()), "false_dismissals": int((r["dismissed"] & (y == 1)).sum()), "dismissed": int(r["dismissed"].sum()), "empty_only_dismissals": int((r["dismissed"] & (r["n_ben"] == 0)).sum()),
                         "ungated_dismissed": int(ug["dismissed"].sum()), "ungated_empty_only": int((ug["dismissed"] & (ug["n_ben"] == 0)).sum()), "ungated_fdr": float(ug["dismissed"][y == 1].mean()),
                         "two_component_gate_fdr": float(two["dismissed"][y == 1].mean()), "two_component_gate_escalation": float((~two["dismissed"]).mean()), "two_component_gate_cost": float(two["cost"].mean()),
                         "fallback_share": float(t.fallback[post].mean()) if post.any() else np.nan})
            for tau in TAUS:
                x = resolve(t, tau_d=tau); d = x["dismissed"]; sweep.append((rho, rep, B, arm, round(float(tau), 6), d[y == 1].mean(), 1 - d.mean(), x["cost"].mean(), x["queries"].mean()))
            if rho == CFG["rho_primary"]:
                alerts.append(pd.DataFrame({"replicate": rep, "budget": B, "arm": arm, "alert": np.arange(len(y)), "campaign": te.campaign, "y": y, "dismissed": r["dismissed"].astype(int), "cost": r["cost"], "queries": r["queries"], "q": r["q"].round(4)}))
                if rep == 0:
                    i, k = np.nonzero(used & (t.order >= 0)); log.append(pd.DataFrame({"budget": B, "arm": arm, "alert": i, "step": k, "query": t.order[i, k], "outcome": te.outcome[i, t.order[i, k]], "q_after": t.q[i, k + 1].round(4), "cost_after": t.cost[i, k + 1], "entropy_fallback": t.fallback[i, k].astype(int)}))
    fit = {"rho": rho, "replicate": rep, "discount": disc, "rho_hat": cc.info["rho_hat"], **{f"platt_{k}_{n}": V[k].platt[i] for k in ("blind", "aggregate", "component") for i, n in enumerate("ab")}}
    return rows, sweep, alerts, log, fit


def jobs(): return [(r, k) for r in [CFG["rho_primary"]] + CFG["rho_secondary"] for k in range(CFG["replicates"])]


def collect(res, out):
    pd.DataFrame([r for a in res for r in a[0]]).to_csv(out / "exp2_replicates.csv", index=False)
    pd.DataFrame([r for a in res for r in a[1]], columns=["rho", "replicate", "budget", "arm", "tau_D", "fdr", "escalation_load", "cost", "queries"]).to_csv(out / "exp2_tau_sweep.csv.gz", index=False)
    pd.concat([d for a in res for d in a[2]]).to_csv(out / "exp2_alerts_rho05.csv.gz", index=False)
    pd.concat([d for a in res for d in a[3]]).to_csv(out / "exp2_decision_log_replicate0.csv.gz", index=False)
    pd.DataFrame([a[4] for a in res]).to_csv(out / "exp2_fitted_parameters.csv", index=False)
