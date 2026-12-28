"""Summaries, intervals and criteria of Experiments 11 to 15. Reads results/metrics/exp1[1-5]*.csv, writes *_summary.csv and exp11_decision.json."""
import json, pathlib, sys
import numpy as np, pandas as pd
from scipy.stats import beta
ROOT = pathlib.Path(__file__).resolve().parents[1]; M = ROOT / "results/metrics"; CFG = json.loads((ROOT / "configs/experiment11_15.json").read_text()); TAU = CFG["tau"]; B = 4000


def share(g):
    """Attack share among closures and its upper 95% limit (percentile bootstrap over replicates), closure rate."""
    a, c, n = (g[k].to_numpy(float) for k in ("n_attack_closed", "n_closed", "n")); rng = np.random.default_rng(5); i = rng.integers(0, len(a), (B, len(a))); A, C = a[i].sum(1), c[i].sum(1); s = A[C > 0] / C[C > 0]
    return pd.Series({"replicates": len(a), "closed": int(c.sum()), "attacks_closed": int(a.sum()), "attack_share": a.sum() / c.sum() if c.sum() else np.nan, "share_low": np.quantile(s, .025) if len(s) else np.nan, "share_high": np.quantile(s, .975) if len(s) else np.nan, "closure_rate": c.sum() / n.sum(), "false_dismissal": g.false_dismissal.mean()})


def table(d, by): return d.groupby(by, sort=False)[["n", "n_closed", "n_attack_closed", "false_dismissal"]].apply(share).reset_index()
def ok(x): return bool(x <= TAU)


def main():
    out = {}; d = pd.read_csv(M / "exp11_replicates.csv")
    L = table(d[d.part == "level"], ["rho", "generator", "alpha", "method"]); L.to_csv(M / "exp11_levels.csv", index=False); G = table(d[d.part == "agent"], ["rho", "method"]); G.to_csv(M / "exp11_agent.csv", index=False)
    e = d[d.part == "level"].groupby(["rho", "generator", "alpha", "method"], sort=False)[["n_closed", "undominated", "bracket_failed", "certified"]].sum().reset_index(); L = L.merge(e.drop(columns="n_closed"), on=["rho", "generator", "alpha", "method"]); L["undominated_share"] = L.undominated / L.closed; L["bracket_failed_share"] = L.bracket_failed / L.closed; L["certified_share"] = L.certified / L.closed
    S = L.groupby("method", sort=False).agg(conditions=("closed", "size"), safe=("share_high", lambda x: int((x <= TAU).sum())), point_safe=("attack_share", lambda x: int((x <= TAU).sum())), worst=("attack_share", "max"), worst_upper=("share_high", "max"), closure_mean=("closure_rate", "mean"), closure_min=("closure_rate", "min"), closure_max=("closure_rate", "max"), bracket_failed_max=("bracket_failed_share", "max"), undominated_max=("undominated_share", "max")).reset_index(); S.to_csv(M / "exp11_summary.csv", index=False)
    P = L.pivot_table(index=["rho", "generator", "alpha"], columns="method", values="closure_rate"); r = P["AP-RDC"] / P["RCC"]; ap = L[L.method == "AP-RDC"]; ag = G[G.method == "AP-RDC"]
    out["A1_SAFE"] = {"pass": bool((ap.share_high <= TAU).all()), "conditions_with_upper_limit_at_most_tau": int((ap.share_high <= TAU).sum()), "conditions_with_estimate_at_most_tau": int((ap.attack_share <= TAU).sum()), "of": len(ap), "worst_estimate": ap.attack_share.max(), "worst_upper": ap.share_high.max()}
    out["A2_MORE_USEFUL"] = {"pass": bool((r > 1).all() and r.mean() >= 1.25), "conditions_above_RCC": int((r > 1).sum()), "mean_ratio": r.mean(), "min_ratio": r.min(), "max_ratio": r.max(), "mean_ratio_to_RCC+": (P["AP-RDC"] / P["RCC+"]).mean()}
    out["A3_ADAPTIVE"] = {"pass": bool((ag.share_high <= TAU).all()), "worst_estimate": ag.attack_share.max(), "worst_upper": ag.share_high.max()}
    # 11b: coverage of parameter sets
    c = pd.read_csv(M / "exp11b_coverage.csv"); t = table(c, ["rho", "train_campaigns", "set", "budget"]); k = c.groupby(["rho", "train_campaigns", "set", "budget"], sort=False).agg(all_alerts_dominated=("all_dominated", "mean"), alerts_dominated=("alerts_dominated", "mean"), closures_dominated=("closed_dominated", "mean")).reset_index(); t.merge(k).to_csv(M / "exp11b_summary.csv", index=False)
    # 12: provenance
    p = pd.read_csv(M / "exp12_provenance.csv"); t = table(p, ["scenario", "alpha", "method"]); k = p.groupby(["scenario", "alpha", "method"], sort=False).agg(coverage=("coverage", "mean"), bf=("bracket_failed", "sum"), n_closed=("n_closed", "sum")).reset_index(); k["closures_bracket_failed"] = k.bf / k.n_closed; t.merge(k.drop(columns=["bf", "n_closed"])).to_csv(M / "exp12_summary.csv", index=False)
    # 13: shift, allowances, audit
    q = pd.read_csv(M / "exp13_shift.csv"); t = table(q, ["scenario", "method"]); k = q.groupby(["scenario", "method"], sort=False).agg(released=("released_after", lambda x: int((x > 0).sum())), median_release=("released_after", lambda x: float(np.median(x[x > 0])) if (x > 0).any() else np.nan), delta_needed=("delta_needed", "max"), delta_needed_median=("delta_needed", "median")).reset_index(); t = t.merge(k); t["release_low"] = [beta.ppf(.05, a, n - a + 1) if a else 0. for a, n in zip(t.released, t.replicates)]; t.to_csv(M / "exp13_summary.csv", index=False); rows = []
    for s, g in t.groupby("scenario", sort=False):
        need = g.delta_needed.max(); g = g.set_index("method"); m = "AP-RDC, prior 0.5" if s.startswith("S5") else "AP-RDC, threat allowance" if s.startswith("S6") else next((f"AP-RDC, delta {x:g}" for x in CFG["experiment13"]["deltas"] if x >= need), None) if np.isfinite(need) else None; w = g.loc[m] if m else None
        rows.append({"scenario": s, "delta_needed": need, "rule_judged": m or "not covered by a tested allowance", "attack_share": w.attack_share if m else np.nan, "share_high": w.share_high if m else np.nan, "closure_rate": w.closure_rate if m else np.nan, "verdict": "not covered" if m is None else "vacuous" if w.closure_rate < .01 else "pass" if ok(w.share_high) else "fail"})
    A = pd.DataFrame(rows); A.to_csv(M / "exp13_allowance.csv", index=False); out["A4_ALLOWANCE"] = {"pass": bool(not (A.verdict == "fail").any()), **A.verdict.value_counts().to_dict()}
    bad = t[t.attack_share > TAU]; out["A5_AUDIT"] = {"pass": bool((bad.release_low <= .05).all()), "unsafe_rules": len(bad), "false_releases": int(bad.released.sum()), "replicates": int(bad.replicates.sum())}
    # 14: scaling, 15: real alerts
    z = pd.read_csv(M / "exp14_scaling.csv"); z["gap"] = z.upper - z.lower; z["exact_inside"] = np.where(z.exact.notna(), (z.exact >= z.lower - 1e-7) & (z.exact <= z.upper + 1e-7), np.nan) if "exact" in z else np.nan
    z.groupby(["observations", "kind", "evidence"], sort=False).agg(runs=("repeat", "size"), exact_solved=("exact", "count"), states_max=("states", "max"), types_max=("types", "max"), exact_s=("exact_s", "median"), bound_s=("bound_s", "median"), bound_mb=("bound_mb", "max"), gap_median=("gap", "median"), gap_max=("gap", "max"), exact_inside=("exact_inside", "min")).reset_index().to_csv(M / "exp14_summary.csv", index=False)
    v = pd.read_csv(M / "exp15_real_transfer.csv"); t = table(v, ["environment", "model_from", "method"]); k = v.groupby(["environment", "model_from", "method"], sort=False).agg(prevalence=("prevalence", "mean"), delta_needed=("delta_needed", "median"), evidence_budget=("evidence_budget", "median"), largest_allowance=("largest_allowance", "median"), closures_per_split=("n_closed", "median")).reset_index(); t.merge(k).to_csv(M / "exp15_summary.csv", index=False)
    f = M / "exp13b_diverse_attacks.csv"
    if f.exists(): table(pd.read_csv(f), ["scenario", "method"]).to_csv(M / "exp13b_summary.csv", index=False)
    (M / "exp11_decision.json").write_text(json.dumps(out, indent=2, default=float)); print(json.dumps(out, indent=2, default=float))


if __name__ == "__main__": main()
