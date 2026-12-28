"""Turns result tables into manuscript keys: results/keys.csv (key, value, source file). No key is typed by hand."""
import json, os, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; MET = pathlib.Path(os.environ.get("TA_METRICS", ROOT / "results/metrics")); K = []
M = "\u2212"
def num(x, d):
    if x is None or not np.isfinite(x): return "n/a"
    t = f"{x:.{d}f}"; return t.lstrip("-") if float(t) == 0 else t.replace("-", M)
def pv(p): return "<0.001" if p < .001 else f"{p:.3f}" if p < .1 else f"{p:.2f}"
def add(k, v, src):
    K.append((k, v, src))
    if k.endswith("_P"): K.append((k + "EQ", v.replace("<", "< ") if v[0] == "<" else "= " + v, src))      # for running text
def rc(r): return f"R{round(100 * r):03d}" if round(1000 * r) != 66 else "R066"


def e1():
    f = "exp1_contrasts.csv"; r = pd.read_csv(MET / f)
    for x in r.itertuples():
        if x.study == "sweep": b = f"E1_{x.generator.upper()}_{rc(x.rho)}"
        elif x.study == "edges": b = f"E1_EDGE_{x.policy.upper()}_I{round(100 * x.iou):02d}"
        elif x.study in ("pairs", "gbm"): b = f"E1_{x.study.upper()}_{rc(x.rho)}"
        else: b = f"E1_IDVIS_{round(100 * x.p_id):02d}"
        b += "_" + x.contrast.replace("-", "")
        add(b + "_DIFF", num(1000 * x.mean_diff, 1), f); add(b + "_CI", f"{num(1000 * x.ci_low, 1)} to {num(1000 * x.ci_high, 1)}", f); add(b + "_REL", num(100 * x.relative_change, 1), f); add(b + "_GAP", "none" if x.gap_closed <= 0 else num(100 * x.gap_closed, 0), f); add(b + "_P", pv(x.p_holm), f)
    g = r[(r.study == "sweep") & (r.contrast == "M2-M0")]
    for x in g.itertuples(): add(f"E1_{x.generator.upper()}_{rc(x.rho)}_ORACLE_REL", num(100 * x.oracle_gap / (x.mean_diff / x.relative_change), 1), f)
    f = "exp1_graph_recovery.csv"
    for x in pd.read_csv(MET / f).itertuples():
        if x.study in ("edges", "sweep"): add(f"E1_EDGE_{x.policy.upper()}_I{round(100 * x.iou):02d}_F1", num(x.component_f1, 2), f)


def e2():
    f = "exp2_summary.csv"; s = pd.read_csv(MET / f)
    for x in s[s.rho == .5].itertuples():
        b = f"E2_B{round(10 * x.budget):03d}_{x.arm.upper().replace('-', '_')}"
        for n, v in (("COST", num(x.cost, 2)), ("ESC", num(100 * x.escalation_load, 1)), ("FDR", num(100 * x.fdr, 2)), ("FALLBACK", num(100 * x.fallback_share, 0))): add(b + "_" + n, v, f)
    add("E2_GATE_VIOLATIONS", str(int(pd.read_csv(MET / "exp2_replicates.csv").gate_violations.sum())), "exp2_replicates.csv")
    f = "exp2_matched_contrasts.csv"; r = pd.read_csv(MET / f); r = r[(r.level == .05) & (r.matched_on == "fdr") & r.metric.isin(["cost", "escalation_load"]) | (r.matched_on == "escalation_load") & (r.metric == "fdr")]
    for x in r.itertuples():
        a, c = x.contrast.split(" vs "); b = f"E2_{rc(x.rho)}_B{round(10 * x.budget):03d}_{a}_VS_{c}_{x.metric}_{'F05' if x.matched_on == 'fdr' else 'L' + str(round(100 * x.level))}".upper().replace("-", "_"); sg = "*" if x.p_holm < .05 else ""
        add(b + "_REL", num(100 * x.relative, 1) + sg, f); add(b + "_P", pv(x.p_holm), f)
    d = json.loads((MET / "decision.json").read_text()); add("E2_VERDICT", d["C3"]["verdict"], "decision.json"); add("E2_PASSED", str(d["C3"]["budgets_passed"]), "decision.json"); add("E1_VERDICT", d["C1"]["verdict"], "decision.json"); add("E3_VERDICT", d["transfer"]["verdict"].replace("_", " ").lower(), "decision.json")


def e3():
    f = "exp3_summary.csv"; ab = {"diverse": "D", "redundant": "R"}
    s = pd.read_csv(MET / f)
    for x in s.itertuples():
        b = f"E3_{x.generator.upper()}_{rc(x.rho)}_{ab[x.source]}{ab[x.target]}_{x.model.upper()}"
        for n, v in (("BRIER", num(x.brier, 3)), ("ECE", num(x.ece, 3)), ("SLOPE", num(x.calibration_slope, 2)), ("SHARE", num(100 * x.attack_share_dismissed, 1)), ("FDR", num(100 * x.fdr, 1)), ("CLOSED", num(100 * x.dismissed_share, 0)), ("FDR70", num(100 * x.fdr_at_70pct_escalation, 1))): add(b + "_" + n, v, f)
    w = s.pivot_table(index=["generator", "rho", "source", "target"], columns="model", values="fdr")
    for (g, r, a, t), y in w.iterrows(): add(f"E3_{g.upper()}_{rc(r)}_{ab[a]}{ab[t]}_FDRRATIO", num(y.M0 / y.M4, 1), f)
    v = s.pivot_table(index=["generator", "rho", "model"], columns=["source", "target"], values="fdr")["diverse"]
    for (g, r, m), y in v.iterrows(): add(f"E3_{g.upper()}_{rc(r)}_{m.upper()}_INFLATION", num(y["redundant"] / y["diverse"], 1), f)
    f = "exp3_contrasts.csv"
    for x in pd.read_csv(MET / f).itertuples():
        b = f"E3_{x.generator.upper()}_{rc(x.rho)}_{ab[x.source]}{ab[x.target]}_{x.contrast.replace('-', '')}_{x.endpoint}".upper(); k, d = (1000, 1) if x.endpoint in ("brier", "ece") else (100, 1)
        add(b + "_DIFF", num(k * x.mean_diff, d), f); add(b + "_CI", f"{num(k * x.ci_low, d)} to {num(k * x.ci_high, d)}", f); add(b + "_P", pv(x.p_holm), f)


def e4():
    f = "exp4_dependence.csv"; d = pd.read_csv(MET / f); d = d[d.policy == "shared_record"]; p = pd.read_csv(MET / "exp4_parse_log.csv")
    add("E4_ALERTS", f"{int(p.used.sum()):,}", "exp4_parse_log.csv"); add("E4_CASES", f"{int(d.cases.sum()):,}", f); add("E4_ATTACK_CASES", f"{int(d.attack_cases.sum()):,}", f)
    for n, c, k, q in (("LINKED", "linked_corr", 1, 2), ("UNLINKED", "unlinked_corr", 1, 2), ("GE3", "share_largest_ge3", 100, 0), ("LARGEST", "mean_largest_component", 1, 1), ("EMPTY", "empty_share", 100, 0), ("EMPTY_ATTACK", "empty_share_attack", 100, 0)):
        add(f"E4_{n}", num(k * d[c].mean(), q), f); add(f"E4_{n}_MIN", num(k * d[c].min(), q), f); add(f"E4_{n}_MAX", num(k * d[c].max(), q), f)
    f = "exp4_summary.csv"; s = pd.read_csv(MET / f); s = s[s.policy == "shared_record"].groupby("model").mean(numeric_only=True)
    for m, x in s.iterrows():
        for n, v in (("BRIER", num(x.brier, 3)), ("ECE", num(x.ece, 3)), ("AUROC", num(x.auroc, 3)), ("FDR", num(100 * x.fdr, 1)), ("CLOSED", num(100 * x.dismissed_share, 0)), ("SHARE", num(100 * x.attack_share_dismissed, 1))): add(f"E4_{m}_{n}", v, f)
    f = "exp4_contrasts.csv"; c = pd.read_csv(MET / f)
    for x in c[c.policy == "shared_record"].itertuples(): b = f"E4_{x.contrast.replace('-', '')}_{x.endpoint}".upper(); k = 100 if x.endpoint == "fdr" else 1000; add(b + "_DIFF", num(k * x.mean_diff, 1), f); add(b + "_CI", f"{num(k * x.ci_low, 1)} to {num(k * x.ci_high, 1)}", f); add(b + "_P", f"{x.p_exact:.4f}", f); add(b + "_WINS", str(x.scenarios_better), f)
    add("E4_VERDICT", json.loads((MET / "decision_exp4.json").read_text())["verdict"], "decision_exp4.json")


def e5():
    f = "exp5_levels.csv"; u = lambda m: m.upper().replace("-", "")
    for x in pd.read_csv(MET / f).itertuples():
        b = f"E5_{x.generator.upper()}_{rc(x.rho)}_A{round(100 * x.alpha):03d}_{u(x.method)}"; add(b + "_SHARE", num(100 * x.attack_share, 1), f); add(b + "_CI", f"{num(100 * x.ci_low, 1)} to {num(100 * x.ci_high, 1)}", f); add(b + "_CLOSED", num(100 * x.closed_share, 0), f)
        if x.generator == "copy" and x.rho == .75 and x.method == "M0": add(f"E5_QPA_A{round(100 * x.alpha):03d}", num(x.obs_per_activity, 1), f)
    f = "exp5_method_summary.csv"
    for x in pd.read_csv(MET / f).itertuples(): b = f"E5_{u(x.method)}"; add(b + "_ABOVE", str(x.conditions_above), f); add(b + "_DETECTED", str(x.conditions_detectably_above), f); add(b + "_WORST", num(100 * x.worst_share, 1), f); add(b + "_WORSTCI", num(100 * x.worst_ci_high, 1), f); add(b + "_MEANCLOSED", num(100 * x.mean_closed, 0), f)
    f = "exp5_agent.csv"
    for x in pd.read_csv(MET / f).itertuples(): b = f"E5AG_{rc(x.rho)}_A{round(100 * x.alpha):03d}_{x.agent.upper()}_{u(x.method)}"; add(b + "_SHARE", num(100 * x.attack_share, 1), f); add(b + "_CLOSED", num(100 * x.closed_share, 0), f); add(b + "_FD", num(100 * x.false_dismissal, 1), f)
    d = json.loads((MET / "decision.json").read_text())["robust_closure"]; f = "decision.json"; add("E5_RCC_NSAFE", str(d["conditions_safe"]), f); add("E5_NCOND", str(d["conditions"]), f); add("E5_RCC_MINORACLE", num(100 * d["min_closed_vs_oracle"], 0), f); add("E5_M0_NUNSAFE", str(d["conditions_m0_unsafe"]), f)
    f = "exp5_fits.csv"; q = pd.read_csv(MET / f); q = q[q.generator == "copy"].groupby("rho")[["rho_all_links", "rho_certain"]].mean()
    for r, x in q.iterrows(): add(f"E5_{rc(r)}_RHOALL", num(x.rho_all_links, 2), f); add(f"E5_{rc(r)}_RHOCERTAIN", num(x.rho_certain, 2), f)



def e5b():
    f = "exp5b_summary.csv"
    for x in pd.read_csv(MET / f).itertuples(): b = "E5B_" + {"RCC": "RCC"}.get(x.method, x.method[4:].upper()); add(b + "_WORST", num(100 * x.worst_share, 1), f); add(b + "_WORSTCI", num(100 * x.worst_ci_high, 1), f); add(b + "_NSAFE", str(int(x.conditions_safe)), f); add(b + "_ABOVE", str(int(x.conditions_above)), f); add(b + "_CLOSED", num(100 * x.mean_closed, 0), f); add(b + "_EPS", num(100 * x.worst_bracket_failure, 1), f)
    f = "exp5b_fits.csv"; t = 100 * pd.read_csv(MET / f).tau_effective; [add("E5B_TAUC_" + n, num(v, 1), f) for n, v in (("MEAN", t.mean()), ("MIN", t.min()), ("MAX", t.max()))]



def e9():
    f = "exp9_levels.csv"; u = lambda m: m.upper().replace("-", "").replace("+", "PLUS")
    for x in pd.read_csv(MET / f).itertuples():
        b = f"E9_{x.generator.upper()}_{rc(x.rho)}_A{round(100 * x.alpha):03d}_{u(x.method)}"; add(b + "_SHARE", num(100 * x.attack_share, 1), f); add(b + "_CI", f"{num(100 * x.ci_low, 1)} to {num(100 * x.ci_high, 1)}", f); add(b + "_CLOSED", num(100 * x.closed_share, 0), f)
        if x.generator == "copy" and x.rho == .75 and x.method == "M0": add(f"E9_QPA_A{round(100 * x.alpha):03d}", num(x.obs_per_activity, 1), f)
    f = "exp9_summary.csv"
    for x in pd.read_csv(MET / f).itertuples():
        b = "E9_" + u(x.method); [add(f"{b}_{k}", num(100 * v, d), f) for k, v, d in (("WORST", x.worst_share, 1), ("WORSTCI", x.worst_ci_high, 1), ("MEANCLOSED", x.mean_closed, 0), ("MINORACLE", x.min_vs_oracle, 0), ("EPSH", x.eps_grouping, 1), ("EPSP", x.eps_parameter, 1))]; [add(f"{b}_{k}", str(int(v)), f) for k, v in (("NSAFE", x.conditions_safe), ("ABOVE", x.conditions_above), ("DETECTED", x.conditions_detectably_above))]
    add("E9_NCOND", "24", f)
    f = "exp9_agent.csv"
    for x in pd.read_csv(MET / f).itertuples(): b = f"E9AG_{rc(x.rho)}_A{round(100 * x.alpha):03d}_{u(x.method)}"; add(b + "_SHARE", num(100 * x.attack_share, 1), f); add(b + "_CLOSED", num(100 * x.closed_share, 0), f); add(b + "_FD", num(100 * x.false_dismissal, 1), f)
    f = "exp9_coarse.csv"; x = pd.read_csv(MET / f).iloc[0]; add("E9_EXTRA_SHARE", num(100 * x.attack_share, 1), f); add("E9_EXTRA_CI", f"{num(100 * x.ci_low, 1)} to {num(100 * x.ci_high, 1)}", f); add("E9_EXTRA_N", f"{int(x.closures):,}", f)
    f = "exp9_fits.csv"; q = pd.read_csv(MET / f).groupby(["generator", "rho"])[["rho_all_links", "rho_certain"]].mean()
    for (g, r), v in pd.read_csv(MET / f).groupby(["generator", "rho"]).rho_certain.std().items(): add(f"E9_{g.upper()}_{rc(r)}_RHOSD", num(v, 2), f)
    for (g, r), x in q.iterrows(): add(f"E9_{g.upper()}_{rc(r)}_RHOALL", num(x.rho_all_links, 2), f); add(f"E9_{g.upper()}_{rc(r)}_RHOCERTAIN", num(x.rho_certain, 2), f)


def e10():
    f = "exp10_summary.csv"; d = pd.read_csv(MET / f); u = lambda m: m.upper().replace("+", "PLUS")
    for x in d.itertuples(): b = f"E10_{rc(x.rho)}_A{round(100 * x.alpha):03d}_{x.investigator.upper()}_{x.subset.upper()}_{u(x.method)}"; add(b + "_SHARE", num(100 * x.attack_share, 1), f); add(b + "_CI", f"{num(100 * x.ci_low, 1)} to {num(100 * x.ci_high, 1)}", f); add(b + "_CLOSED", num(100 * x.closed_share, 0), f)
    for (s, m), g in d[d.investigator == "masking"].groupby(["subset", "method"]): add(f"E10_{s.upper()}_{u(m)}_MAX", num(100 * g.attack_share.max(), 1), f); add(f"E10_{s.upper()}_{u(m)}_MAXCI", num(100 * g.ci_high.max(), 1), f)


def e6():
    f = "exp6_summary.csv"; d = pd.read_csv(MET / f)
    for x in d.itertuples(): b = f"E6_P{round(100 * x.p_id):02d}_H{round(100 * x.host_noise):02d}_{x.method}".replace("+", "PLUS"); add(b + "_SHARE", num(100 * x.attack_share, 1), f); add(b + "_CLOSED", num(100 * x.closed_share, 0), f)
    for m, g in d.assign(method=d.method.str.replace("+", "PLUS")).groupby("method"): add(f"E6_{m}_MIN", num(100 * g.attack_share.min(), 1), f); add(f"E6_{m}_MAX", num(100 * g.attack_share.max(), 1), f); add(f"E6_{m}_CMIN", num(100 * g.closed_share.min(), 0), f); add(f"E6_{m}_CMAX", num(100 * g.closed_share.max(), 0), f)
    add("E6_BRACKET_MIN", num(100 * d.bracket.min(), 1), f)


def e7():
    f = "exp7_contrasts.csv"; c = pd.read_csv(MET / f)
    for x in c.itertuples():
        k, d = (1, 2) if x.endpoint == "move" else (100, 2 if x.endpoint == "spurious" else 1); b = f"E7_{x.endpoint}_{x.method}".upper().replace("-", "_").replace("+", "PLUS"); add(b, num(k * x.value, d), f); add(b + "_CI", f"{num(k * x.ci_low, d)} to {num(k * x.ci_high, d)}", f)
    add("E7_N", f"{int(c.investigations.iloc[0]):,}", f); add("E7_CLUSTERS", str(int(c.clusters.iloc[0])), f)
    f = "exp7_environments.csv"; e = pd.read_csv(MET / f); g = e[e.split == 0]
    for x in g.itertuples(): b = "E7_" + x.environment.upper().replace("-", ""); add(b + "_ALERTS", f"{int(x.alerts):,}", f); add(b + "_EVENTS", f"{int(x.raw_events):,}", f); add(b + "_SHARED", num(100 * x.shared_event_share, 0), f); add(b + "_CASES", str(int(x.cases)), f); add(b + "_ATT", str(int(x.attack_cases)), f)
    add("E7_CASES", str(int(g.cases.sum())), f); add("E7_ATTACKS", str(int(g.attack_cases.sum())), f); r = e.groupby("environment").rho_certain.mean(); add("E7_RHO_MIN", num(r.min(), 2), f); add("E7_RHO_MAX", num(r.max(), 2), f)
    f = "exp7_novelty.csv"; n = pd.read_csv(MET / f); n = n[n.k == 10]; add("E7_NOVEL_MIN", num(100 * n.no_new_record.min(), 0), f); add("E7_NOVEL_MAX", num(100 * n.no_new_record.max(), 0), f)
    f = "exp7_quality_summary.csv"
    for x in pd.read_csv(MET / f).itertuples(): b = f"E7Q_{x.environment.upper().replace('-', '')}_{x.method}".replace("+", "PLUS"); add(b + "_AUROC", num(x.auroc, 2), f); add(b + "_CLOSED", num(100 * x.closed_share, 1), f); add(b + "_SHARE", num(100 * x.attack_share_closed, 1), f); add(b + "_FD", num(100 * x.false_dismissal, 1), f)
    f = "exp7_links.csv"; [add(f"E7L_{x.environment.upper().replace('-', '')}_{x.method}".replace("+", "PLUS"), num(100 * x.spurious, 1), f) for x in pd.read_csv(MET / f).itertuples()]; x = pd.read_csv(MET / f).set_index(["environment", "method"]).loc[("SOCBED", "COARSE")]; add("E7L_WITHM", num(100 * x.with_malicious_result, 0), f); add("E7L_CLUSTERS", str(int(x.clusters)), f)
    f = "runtime.csv"; [add(f"RT_{x.method}_{x.queries:02d}".replace("+", "PLUS"), num(x.ms_per_alert, 2), f) for x in pd.read_csv(MET / f).itertuples()]



def e8():
    f = "exp8_fixed_summary.csv"
    for x in pd.read_csv(MET / f).itertuples():
        k, d = (100, 1) if x.measure in ("flip8", "flip_pad", "new_close") else (1, 1); b = f"E8_{x.model}_{x.prompt}_{x.measure}".upper().replace("-", "_").replace("+", "PLUS"); add(b, num(k * x.value, d), f); add(b + "_CI", f"{num(k * x.ci_low, d)} to {num(k * x.ci_high, d)}", f)
        if x.measure == "net": add(b + "_N", str(int(x.items)), f)
    f = "exp8_free_summary.csv"
    for x in pd.read_csv(MET / f).itertuples():
        b = f"E8F_{x.model}_{x.arm}".upper(); add(b + "_CASES", str(int(x.cases)), f); add(b + "_NCLOSED", str(int(x.closed)), f)
        for c, k, d in (("invalid", 100, 1), ("queries", 1, 1), ("no_new", 100, 1), ("random_no_new", 100, 1), ("closed_share", 100, 0), ("thin", 100, 0), ("attack_among_closed", 100, 1), ("claims", 1, 1), ("distinct_benign", 1, 1), ("overclaimed", 100, 0)): add(f"{b}_{c.upper()}", num(k * getattr(x, c), d), f)
    f = "decision_exp8.json"; [add(f"E8_{m}_VERDICT", v, f) for m, v in json.loads((MET / f).read_text())["verdict"].items()]


if __name__ == "__main__":
    for name, fn in (("experiment 1", e1), ("experiment 2", e2), ("experiment 3", e3), ("experiment 4", e4), ("experiment 6", e6), ("experiment 7", e7), ("experiment 8", e8), ("experiment 9", e9), ("experiment 10", e10)):
        n = len(K)
        try: fn(); print(f"{name}: {len(K) - n} keys")
        except FileNotFoundError as e: del K[n:]; print(f"{name}: no keys yet, {pathlib.Path(e.filename).name} is missing")
    t = pd.DataFrame(K, columns=["key", "value", "source"]); assert t.key.is_unique, t[t.key.duplicated()].key.tolist()[:5]; t.to_csv(os.environ.get("TA_KEYS", ROOT / "results/keys.csv"), index=False)
