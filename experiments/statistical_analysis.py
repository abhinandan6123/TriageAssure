"""Paired statistics from the raw CSVs, then the pre-declared decision rules. Replicates (fresh campaigns, refitted models) are the independent unit."""
import sys, json, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
from triage_assure import metrics as M
OUT = ROOT / "results/metrics"; C1 = json.loads((ROOT / "configs/experiment1.json").read_text()); C2 = json.loads((ROOT / "configs/experiment2.json").read_text())
decision = {}


def summ(d, **k):
    d = np.asarray(d, float); lo, hi = M.bootstrap_ci(d); return {**k, "mean_diff": d.mean(), "ci_low": lo, "ci_high": hi, "effect_dz": d.mean() / d.std(ddof=1) if d.std(ddof=1) > 0 else np.nan, "p": M.sign_flip_p(d), "n_replicates": len(d)}


def exp1():
    df = pd.read_csv(OUT / "exp1_replicates.csv"); keys = ["study", "generator", "rho", "policy", "iou", "p_id", "structure"]
    df.groupby(keys + ["model"])[["brier", "log_loss", "ece", "auroc", "auprc"]].agg(["mean", "std"]).pipe(lambda x: x.set_axis(["_".join(c) for c in x.columns], axis=1)).reset_index().to_csv(OUT / "exp1_summary.csv", index=False)
    rows = []
    for k, g in df.groupby(keys):
        w = g.pivot(index="replicate", columns="model", values="brier"); gap = (w.M0 - w.oracle).mean()
        for a, b in [("M1", "M0"), ("M2", "M0"), ("M3", "M0"), ("M3", "M2"), ("M2", "M1"), ("M4", "M0"), ("M4", "M2")]:
            if a not in w: continue
            d = w[a] - w[b]; rows.append(summ(d, **dict(zip(keys, k)), contrast=f"{a}-{b}", relative_change=d.mean() / w[b].mean(), oracle_gap=gap, gap_closed=-d.mean() / gap))
    r = pd.DataFrame(rows); r["family"] = r.study + "/" + r.generator + "/" + np.where(r.contrast.isin(["M1-M0", "M2-M0", "M3-M0"]), "primary", "secondary")
    r["p_holm"] = r.groupby("family").p.transform(M.holm); r.to_csv(OUT / "exp1_contrasts.csv", index=False)
    e = df[(df.model == "M2") & df.study.isin(["edges", "sweep", "idvis"]) & (df.rho == .5) & (df.generator == "copy")]
    e.groupby(["study", "policy", "iou", "p_id"])[["edge_precision", "edge_recall", "component_precision", "component_recall", "component_f1"]].mean().reset_index().to_csv(OUT / "exp1_graph_recovery.csv", index=False)
    # Within-replicate campaign bootstrap, reported beside the replicate analysis
    P = pd.read_csv(OUT / "exp1_predictions.csv.gz"); rng = np.random.default_rng(1); cb = []
    for rho, g in P.groupby("rho"):
        for m in ("M1", "M2", "M3", "M4"):
            u = ((g[m] - g.y) ** 2 - (g.M0 - g.y) ** 2).groupby([g.replicate, g.campaign]).mean().to_numpy()
            bs = u[rng.integers(0, len(u), (5000, len(u)))].mean(1); cb.append({"rho": rho, "contrast": f"{m}-M0", "mean_diff": u.mean(), "ci_low": np.quantile(bs, .025), "ci_high": np.quantile(bs, .975), "n_campaigns": len(u)})
    pd.DataFrame(cb).to_csv(OUT / "exp1_campaign_bootstrap.csv", index=False)
    s = r[(r.study == "sweep") & (r.generator == "copy") & (r.contrast == "M2-M0")].set_index("rho"); dr = C1["decision_rule"]
    sig = all(s.p_holm[x] < .05 and s.mean_diff[x] < 0 for x in (.5, .75)); gap = all(s.gap_closed[x] >= dr["min_gap_closed"] for x in (.5, .75)); safe = s.mean_diff[0.] <= dr["max_harm_rho0"]
    decision["C1"] = {"verdict": "GO" if sig and gap and safe else "MODIFY" if sig else "NO-GO", "detectable": bool(sig), "gap_ok": bool(gap), "no_harm_at_rho0": bool(safe), **{f"rho_{x}": {k: float(s[k][x]) for k in ("mean_diff", "ci_low", "ci_high", "p_holm", "gap_closed", "relative_change")} for x in s.index}}


def exp2():
    df = pd.read_csv(OUT / "exp2_replicates.csv"); sw = pd.read_csv(OUT / "exp2_tau_sweep.csv.gz")
    num = [c for c in df.columns if c not in ("rho", "replicate", "budget", "arm")]
    df.groupby(["rho", "budget", "arm"])[num].mean().reset_index().to_csv(OUT / "exp2_summary.csv", index=False)
    # Interpolate each replicate's operating curve at the matched level. NaN where a curve does not reach it.
    def at(g, x, y, v):
        g = g.sort_values("tau_D"); xs, ys = g[x].to_numpy(), g[y].to_numpy()
        if x == "escalation_load": xs, ys = xs[::-1], ys[::-1]
        return np.interp(v, xs, ys) if xs.min() <= v <= xs.max() else np.nan
    rec = []
    for k, g in sw.groupby(["rho", "replicate", "budget", "arm"]):
        for v in C2["matched_fdr"]:
            for y in ("cost", "queries", "escalation_load"): rec.append((*k, "fdr", v, y, at(g, "fdr", y, v)))
        for v in C2["matched_escalation_load"]:
            for y in ("fdr", "cost"): rec.append((*k, "escalation_load", v, y, at(g, "escalation_load", y, v)))
    m = pd.DataFrame(rec, columns=["rho", "replicate", "budget", "arm", "matched_on", "level", "metric", "value"]); m.to_csv(OUT / "exp2_matched_replicates.csv.gz", index=False)
    pairs = [("component-dvi", b) for b in ("component-fixed", "component-cheapest", "component-information", "hybrid", "blind-dvi", "aggregate-dvi", "oracle")] + [("component-fixed", "blind-fixed"), ("component-cheapest", "blind-cheapest"), ("blind-dvi", "blind-cheapest"), ("blind-dvi", "blind-fixed")]
    rows = []
    for k, g in m.groupby(["rho", "budget", "matched_on", "level", "metric"]):
        w = g.pivot(index="replicate", columns="arm", values="value")
        for a, b in pairs:
            d = (w[a] - w[b]).dropna()
            if len(d) >= 10: rows.append(summ(d, **dict(zip(["rho", "budget", "matched_on", "level", "metric"], k)), contrast=f"{a} vs {b}", value_a=w[a][d.index].mean(), value_b=w[b][d.index].mean(), relative=d.mean() / w[b][d.index].mean()))
    r = pd.DataFrame(rows); r["p_holm"] = r.groupby(["rho", "matched_on", "level", "metric"]).p.transform(M.holm); r.to_csv(OUT / "exp2_matched_contrasts.csv", index=False)
    A = pd.read_csv(OUT / "exp2_alerts_rho05.csv.gz"); mc = []
    for B, g in A[A.y == 1].groupby("budget"):
        w = g.pivot(index=["replicate", "alert"], columns="arm", values="dismissed").astype(bool)
        for a, b in pairs[:7]: mc.append({"budget": B, "contrast": f"{a} vs {b}", "attacks": len(w), **M.mcnemar_exact(w[a].to_numpy(), w[b].to_numpy())})
    mc = pd.DataFrame(mc); mc["p_holm"] = M.holm(mc.p); mc.to_csv(OUT / "exp2_mcnemar.csv", index=False)
    s = r[(r.rho == .5) & (r.matched_on == "fdr") & (r.level == .05) & (r.metric == "cost")].set_index(["contrast", "budget"]); dr = C2["decision_rule"]; ok = {}; dep = {}
    for B in C2["budgets"]:
        alt = [f"component-dvi vs component-{x}" for x in ("fixed", "cheapest", "information")]; alt = [a for a in alt if (a, B) in s.index]
        best = min(alt, key=lambda a: s.value_b[(a, B)]); t = s.loc[(best, B)]; ok[B] = {"best_non_dvi": best, "relative": float(t.relative), "ci": [float(t.ci_low), float(t.ci_high)], "pass": bool(t.ci_high < 0 and -t.relative >= dr["min_saving"])}
        h = s.loc[("component-dvi vs hybrid", B)]; dep[B] = {"relative": float(h.relative), "ci": [float(h.ci_low), float(h.ci_high)], "pass": bool(h.ci_high < 0)}
    n = sum(v["pass"] for v in ok.values()); nd = sum(v["pass"] for v in dep.values())
    decision["C3"] = {"verdict": "GO" if n >= 3 else "MODIFY" if n else "NO-GO", "budgets_passed": n, "by_budget": ok, "dependence_aware_selection": {"budgets_passed": nd, "by_budget": dep}}
    decision["gate_violations_total"] = int(df.gate_violations.sum())


def exp3():
    C3 = json.loads((ROOT / "configs/experiment3.json").read_text()); df = pd.read_csv(OUT / "exp3_replicates.csv"); key = ["generator", "rho", "source", "target"]
    met = ["brier", "ece", "calibration_slope", "attack_share_dismissed", "mean_risk_dismissed", "dismissed_share", "fdr", "fdr_at_70pct_escalation"]
    df.groupby(key + ["model"])[met].mean().reset_index().to_csv(OUT / "exp3_summary.csv", index=False); rows = []
    for k, g in df.groupby(key):
        for e in ("brier", "attack_share_dismissed", "ece", "fdr_at_70pct_escalation", "fdr", "dismissed_share"):
            w = g.pivot(index="replicate", columns="model", values=e)
            for a, b in (("M4", "M0"), ("M4", "M2"), ("M2", "M0"), ("M1", "M0"), ("M4", "oracle")):
                d = (w[a] - w[b]).dropna(); rows.append(summ(d, **dict(zip(key, k)), endpoint=e, contrast=f"{a}-{b}", value_a=w[a].mean(), value_b=w[b].mean()))
    r = pd.DataFrame(rows); r["primary"] = (r.source == "diverse") & (r.target == "redundant") & (r.generator == "copy") & (r.contrast == "M4-M0") & r.endpoint.isin(["brier", "attack_share_dismissed"]) & r.rho.isin([.5, .75])
    r["p_holm"] = r.groupby(["primary", "generator", "endpoint"]).p.transform(M.holm); r.loc[r.primary, "p_holm"] = M.holm(r[r.primary].p); r.to_csv(OUT / "exp3_contrasts.csv", index=False)
    x = r[r.primary].set_index(["endpoint", "rho"]); good = lambda e: all(x.mean_diff[(e, q)] < 0 and x.p_holm[(e, q)] < .05 for q in (.5, .75))
    b = r[(r.generator == "copy") & (r.contrast == "M4-M0") & (r.endpoint == "brier") & (r.source == "diverse")].set_index(["target", "rho"]).mean_diff
    larger = all(b[("redundant", q)] < b[("diverse", q)] for q in (.5, .75)); B, A = good("brier"), good("attack_share_dismissed")
    decision["transfer"] = {"verdict": "SUPPORTED" if B and A and larger else "PARTIAL" if B else "NOT_SUPPORTED", "brier": bool(B), "attack_share_dismissed": bool(A), "advantage_larger_under_shift": bool(larger),
                            "primary": [{**{c: (float(v) if c != "endpoint" else v) for c, v in q.items()}} for q in x.reset_index()[["endpoint", "rho", "value_a", "value_b", "mean_diff", "ci_low", "ci_high", "p_holm"]].to_dict("records")]}


def share_ci(g, seed=0):
    """Attack share among closed alerts, pooled over replicates, with a replicate bootstrap."""
    a, n = g.n_attack_closed.to_numpy(float), g.n_closed.to_numpy(float); i = np.random.default_rng(seed).integers(0, len(a), (10000, len(a))); b = a[i].sum(1) / np.maximum(n[i].sum(1), 1)
    return {"attack_share": a.sum() / max(n.sum(), 1), "ci_low": np.quantile(b, .025), "ci_high": np.quantile(b, .975)}


def exp5():
    d = pd.read_csv(OUT / "exp5_replicates.csv"); num = ["brier", "closed_share", "joint_risk", "false_dismissal", "obs_per_activity", "bracket"]
    f = lambda q, key: pd.DataFrame([{**dict(zip(key, k)), **share_ci(g), **g[num].mean().to_dict()} for k, g in q.groupby(key)])
    L = f(d[d.part == "level"], ["generator", "rho", "alpha", "method"]); L.to_csv(OUT / "exp5_levels.csv", index=False); f(d[d.part == "agent"], ["rho", "alpha", "agent", "method"]).to_csv(OUT / "exp5_agent.csv", index=False)
    w = L.set_index(["generator", "rho", "alpha", "method"]); C = L[["generator", "rho", "alpha"]].drop_duplicates().itertuples(index=False); r = [{"generator": c[0], "rho": c[1], "alpha": c[2], "rcc_ci_high": w.ci_high[(*c, "RCC")], "m0_ci_low": w.ci_low[(*c, "M0")], "rcc_vs_oracle_closed": w.closed_share[(*c, "RCC")] / w.closed_share[(*c, "oracle")]} for c in C]; r = pd.DataFrame(r)
    v = L.assign(bad=L.ci_low > .04, over=L.attack_share > .04).groupby("method").agg(conditions_detectably_above=("bad", "sum"), conditions_above=("over", "sum"), worst_share=("attack_share", "max"), worst_ci_high=("ci_high", "max"), mean_closed=("closed_share", "mean")).reset_index(); v.to_csv(OUT / "exp5_method_summary.csv", index=False)
    decision["robust_closure"] = {"SAFE": bool((r.rcc_ci_high <= .04).all()), "USEFUL": bool((r.rcc_vs_oracle_closed >= .5).all()), "NEEDED": bool((r.m0_ci_low > .04).any()), "conditions": len(r), "conditions_safe": int((r.rcc_ci_high <= .04).sum()), "worst_rcc_ci_high": float(r.rcc_ci_high.max()), "min_closed_vs_oracle": float(r.rcc_vs_oracle_closed.min()), "conditions_m0_unsafe": int((r.m0_ci_low > .04).sum())}



def exp5b():
    d = pd.read_csv(OUT / "exp5b_replicates.csv"); key = ["generator", "rho", "alpha", "method"]; L = pd.DataFrame([{**dict(zip(key, k)), **share_ci(g), "closed_share": g.closed_share.mean(), "bracket_failed_among_closed": g.n_bracket_failed_closed.sum() / max(g.n_closed.sum(), 1)} for k, g in d.groupby(key)]); L.to_csv(OUT / "exp5b_levels.csv", index=False)
    L.assign(safe=L.ci_high <= .04, over=L.attack_share > .04).groupby("method").agg(worst_share=("attack_share", "max"), worst_ci_high=("ci_high", "max"), conditions_safe=("safe", "sum"), conditions_above=("over", "sum"), mean_closed=("closed_share", "mean"), worst_bracket_failure=("bracket_failed_among_closed", "max")).reset_index().to_csv(OUT / "exp5b_summary.csv", index=False)
    t = L[L.method == "RCC-true"]; decision["guarantee_check"] = {"conditions": len(t), "true_parameters_within_tau_plus_epsilon": int((t.attack_share <= .04 + t.bracket_failed_among_closed).sum())}



def exp9():
    d = pd.read_csv(OUT / "exp9_replicates.csv"); key = ["generator", "rho", "alpha", "method"]; v = d[(d.part == "level") & (d.method != "COARSE-not-RCC")]
    L = pd.DataFrame([{**dict(zip(key, k)), **share_ci(g), "closed_share": g.closed_share.mean(), "false_dismissal": g.false_dismissal.mean(), "obs_per_activity": g.obs_per_activity.mean(), "eps_grouping": g.bracket_failed_closed.sum() / max(g.n_closed.sum(), 1), "eps_parameter": g.parameter_failed_closed.sum() / max(g.n_closed.sum(), 1)} for k, g in v.groupby(key)]); o = L[L.method == "oracle"].set_index(key[:3]).closed_share; L["vs_oracle"] = [x.closed_share / o[(x.generator, x.rho, x.alpha)] for x in L.itertuples()]; L.to_csv(OUT / "exp9_levels.csv", index=False)
    M9 = L.assign(safe=L.ci_high <= .04, over=L.attack_share > .04, bad=L.ci_low > .04).groupby("method").agg(worst_share=("attack_share", "max"), worst_ci_high=("ci_high", "max"), conditions_safe=("safe", "sum"), conditions_above=("over", "sum"), conditions_detectably_above=("bad", "sum"), mean_closed=("closed_share", "mean"), min_vs_oracle=("vs_oracle", "min"), eps_grouping=("eps_grouping", "max"), eps_parameter=("eps_parameter", "max")).reset_index(); M9.to_csv(OUT / "exp9_summary.csv", index=False); s = M9.set_index("method")
    pd.DataFrame([{**dict(zip(["rho", "alpha", "method"], k)), **share_ci(g), "closed_share": g.closed_share.mean(), "false_dismissal": g.false_dismissal.mean()} for k, g in d[d.part == "agent"].groupby(["rho", "alpha", "method"])]).to_csv(OUT / "exp9_agent.csv", index=False)
    x = d[d.method == "COARSE-not-RCC"]; pd.DataFrame([{**share_ci(x), "closures": int(x.n_closed.sum()), "alerts": int(x.parameter_failed_closed.sum()), "alerts_where_maximum_is_higher": int(x.bracket_failed_closed.sum())}]).to_csv(OUT / "exp9_coarse.csv", index=False)
    decision["confirmation"] = {"H1_SAFE": bool(s.conditions_safe["RCC"] == 24), "H2_USEFUL": bool(s.min_vs_oracle["RCC"] >= .5), "H3_SAFE_PLUS": bool(s.conditions_safe["RCC+"] == 24), "H4_AVERAGING_UNSAFE": bool(s.conditions_detectably_above["AVERAGE"] > 0)}


def exp10():
    d = pd.read_csv(OUT / "exp10_replicates.csv"); key = ["rho", "alpha", "investigator", "subset", "method"]; L = pd.DataFrame([{**dict(zip(key, k)), **share_ci(g), "closed_share": g.closed_share.mean(), "n_closed": g.n_closed.sum()} for k, g in d.groupby(key)]); L.to_csv(OUT / "exp10_summary.csv", index=False); m = L[L.investigator == "masking"]
    decision["masking"] = {"MASKING": bool((m[(m.method == "COARSE") & (m.subset == "conflicting")].ci_low > .04).any()), "RCC_HOLDS": bool((m[(m.method == "RCC") & (m.subset == "all")].ci_high <= .04).all())}


def exp6():
    d = pd.read_csv(OUT / "exp6_replicates.csv"); pd.DataFrame([{**dict(zip(["p_id", "host_noise", "method"], k)), **share_ci(g), **g[["closed_share", "bracket", "certain_pairs", "rho_certain", "false_dismissal"]].mean().to_dict()} for k, g in d.groupby(["p_id", "host_noise", "method"])]).to_csv(OUT / "exp6_summary.csv", index=False)


def exp7():
    s = pd.read_csv(OUT / "exp7_stress.csv.gz"); lg = lambda q: np.log(np.clip(q, 1e-6, 1 - 1e-6) / (1 - np.clip(q, 1e-6, 1 - 1e-6))); s["l"] = lg(s.q); key = ["environment", "cluster", "case", "draw", "y"]; parts = {}
    for (m, k), g in s.groupby(["method", "split"]):
        w = g.pivot(index=key, columns="repeats", values="l"); c = g.pivot(index=key, columns="repeats", values="closable"); o = pd.DataFrame({"move": (w[8] - w[0]).abs(), "spurious": ((c[0] == 0) & (c[list(range(1, 9))] == 1).any(axis=1)).astype(float), "base_closed": c[0].astype(float)}, index=w.index)
        for fr in (.1, .2, .3): t = w[0].groupby(level=0).transform(lambda v: np.quantile(v, fr)); base = w[0] <= t; o[f"matched{round(100 * fr)}"] = np.where(base, np.nan, (w[list(range(1, 9))].le(t, axis=0)).any(axis=1))
        parts.setdefault(m, []).append(o)
    U = {m: sum(x.fillna(0) for x in v) / len(v) for m, v in parts.items()}; N = {m: {c: sum(x[c].notna().astype(float) for x in v) / len(v) for c in v[0]} for m, v in parts.items()}
    idx = U["M0"].index; cl = idx.get_level_values("cluster"); codes, names = pd.factorize(cl); B = np.random.default_rng(0).integers(0, len(names), (4000, len(names))); W = np.stack([np.bincount(b, minlength=len(names)) for b in B]); rows = []
    agg = lambda v: np.bincount(codes, v, minlength=len(names)); y = idx.get_level_values("y").to_numpy()
    for e in ("move", "spurious", "matched10", "matched20", "matched30"):
        S = {m: (agg(U[m][e].to_numpy()), agg(N[m][e].to_numpy())) for m in U}
        for m, (a, n) in S.items(): b = (W @ a) / (W @ n); at = y == 1; rows.append({"endpoint": e, "method": m, "value": a.sum() / n.sum(), "ci_low": np.quantile(b, .025), "ci_high": np.quantile(b, .975), "value_attack": U[m][e][at].sum() / N[m][e][at].sum()})
        for m in U:
            if m == "RCC": continue
            d = (W @ S["RCC"][0]) / (W @ S["RCC"][1]) - (W @ S[m][0]) / (W @ S[m][1]); rows.append({"endpoint": e, "method": f"RCC-{m}", "value": S["RCC"][0].sum() / S["RCC"][1].sum() - S[m][0].sum() / S[m][1].sum(), "ci_low": np.quantile(d, .025), "ci_high": np.quantile(d, .975)})
    r = pd.DataFrame(rows); r["clusters"] = len(names); r["investigations"] = len(idx); r.to_csv(OUT / "exp7_contrasts.csv", index=False)
    e = pd.concat([U[m].assign(method=m) for m in U]).reset_index().groupby(["environment", "method"])[["move", "spurious"]].mean().reset_index(); e.to_csv(OUT / "exp7_by_environment.csv", index=False)
    pd.read_csv(OUT / "exp7_quality.csv").groupby(["environment", "method"]).mean(numeric_only=True).drop(columns="split").reset_index().to_csv(OUT / "exp7_quality_summary.csv", index=False)
    x = r.set_index(["endpoint", "method"]); decision["real_alerts"] = {"spurious_M0": float(x.value[("spurious", "M0")]), "spurious_RCC": float(x.value[("spurious", "RCC")]), "difference_ci": [float(x.ci_low[("spurious", "RCC-M0")]), float(x.ci_high[("spurious", "RCC-M0")])]}


if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2", "3", "6", "7", "9", "10"]
    if "1" in which: exp1()
    if "2" in which: exp2()
    if "3" in which: exp3()
    if "5" in which: exp5()
    if "5b" in which: exp5b()
    if "9" in which: exp9()
    if "10" in which: exp10()
    if "6" in which: exp6()
    if "7" in which: exp7()
    (OUT / "decision.json").write_text(json.dumps(decision, indent=1)); print(json.dumps(decision, indent=1))
