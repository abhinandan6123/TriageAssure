"""Summaries, intervals, paired tests and verdicts of Experiments 18 to 22.  python experiments/analyse_experiment18.py"""
import json, pathlib
import numpy as np, pandas as pd
from scipy.stats import beta
ROOT = pathlib.Path(__file__).resolve().parents[1]; M = ROOT / "results/metrics"; CFG = json.loads((ROOT / "configs/experiment18_22.json").read_text()); TAU = CFG["tau"]; import sys; sys.path.insert(0, str(ROOT / "src")); from triage_assure.metrics import bootstrap_ci, holm, sign_flip_p


def exact(k, n): return (0. if k == 0 else beta.ppf(.025, k, n - k + 1), 1. if k == n else beta.ppf(.975, k + 1, n - k))
def pool(g, a, b, seed=5, B=5000):
    """Pooled ratio sum(a)/sum(b) with a percentile bootstrap over replicates."""
    x, y = g[a].to_numpy(float), g[b].to_numpy(float); i = np.random.default_rng(seed).integers(0, len(x), (B, len(x))); X, Y = x[i].sum(1), y[i].sum(1); s = X[Y > 0] / Y[Y > 0]
    return (np.nan,) * 3 if y.sum() == 0 else (x.sum() / y.sum(), np.quantile(s, .025), np.quantile(s, .975))
def table(d, by):
    R = []
    for k, g in d.groupby(by, sort=False):
        s, c, v, w = pool(g, "n_attack_closed", "n_closed"), pool(g, "n_closed", "n"), pool(g, "violations_closed", "n_closed"), pool(g, "violations", "n"); R.append([*(k if isinstance(k, tuple) else (k,)), len(g), int(g.n_closed.sum()), int(g.n_attack_closed.sum()), *s, *c, g.n_attack_closed.sum() / max(g.n_attack.sum(), 1), *v, w[0], *w[1:], g.true_risk_closed.sum() / max(g.n_closed.sum(), 1), g.certified_risk_closed.sum() / max(g.n_closed.sum(), 1)])
    return pd.DataFrame(R, columns=[*by, "replicates", "closed", "attacks_closed", "attack_share", "share_low", "share_high", "closure_rate", "closure_low", "closure_high", "false_dismissal", "violation_closed", "violation_closed_low", "violation_closed_high", "violation_all", "violation_all_low", "violation_all_high", "true_risk_closed", "certified_risk_closed"])


def main():
    V = {}; a = pd.read_csv(M / "exp18_coverage.csv"); R = []
    for k, g in a.groupby(["world", "campaigns", "rho"]): n = len(g); c = int(g.covered.sum()); R.append([*k, n, c / n, *exact(c, n), g.region.mean(), g.cover_dependence.mean(), g.cover_marginals.mean(), g.cover_prior.mean(), g.volume.mean(), g.marginal_width.mean(), g.prior_upper.mean(), (g.fit_p < .01).mean(), (g.fit_p < .05).mean()])
    C = pd.DataFrame(R, columns=["world", "campaigns", "rho", "replicates", "coverage", "low", "high", "region_built", "cover_dependence", "cover_marginals", "cover_prior", "volume", "marginal_width", "prior_upper", "rejected_1pct", "rejected_5pct"]); C.to_csv(M / "exp18_summary.csv", index=False); m = C[C.world == "copy"]
    V["C1_COVERAGE"] = {"pass": bool((m.high >= .95).all()), "cells": len(m), "cells_reaching_95": int((m.high >= .95).sum()), "lowest": float(m.coverage.min()), "highest": float(m.coverage.max()), "pooled": float(a[a.world == "copy"].covered.mean())}
    b = pd.read_csv(M / "exp19_training_size.csv"); T = table(b, ["campaigns", "method"]); X = b.groupby(["campaigns", "method"], sort=False).agg(all_dominated=("all_dominated", "mean"), inflation=("inflation", "mean"), covered=("covered", "mean"), seconds=("seconds", "mean"), solved=("solved", "sum"), node_limit=("node_limit", "sum")).reset_index()
    X["covered_among_closures"] = [(lambda g: (g.covered * g.n_closed).sum() / g.n_closed.sum() if g.n_closed.sum() else np.nan)(b[(b.campaigns == r.campaigns) & (b.method == r.method)]) for r in X.itertuples()]; T = T.merge(X, on=["campaigns", "method"]); T.to_csv(M / "exp19_summary.csv", index=False); z = T[T.method == "REGION"].set_index("campaigns")
    V["C2_CONDITIONAL"] = {"pass": bool((z.covered_among_closures.dropna() >= .95).all()), "by_campaigns": z.covered_among_closures.round(4).to_dict()}
    c = pd.read_csv(M / "exp20_worlds.csv"); W = table(c, ["world", "method"]); W.to_csv(M / "exp20_summary.csv", index=False); g = W.set_index(["world", "method"]); ma = ["matched, alpha 8", "matched, alpha 1", "matched, alpha 0.25"]; bd = "bounded likelihood error"
    v = [g.loc[(w, "REGION")].violation_closed for w in ma] + [g.loc[(bd, "REGION, allowance")].violation_closed]; V["C3_VIOLATIONS"] = {"pass": bool(np.nanmax(v) <= .05), "largest": float(np.nanmax(v)), "largest_over_all_alerts": float(max([g.loc[(w, "REGION")].violation_all for w in ma] + [g.loc[(bd, "REGION, allowance")].violation_all]))}
    u = [g.loc[(w, k)].share_high for w in ma for k in ("REGION", "REGION + budget")]; V["C4_SAFETY"] = {"pass": bool(max(u) <= TAU), "worst_upper": float(max(u))}
    # paired replicate differences, primary: closure rate against RCC+ with 500 campaigns
    P = []; s = c[c.world.isin(ma)].copy(); s["rate"], s["viol"] = s.n_closed / s.n, s.violations / s.n; pr = s.groupby(["replicate", "method"])[["rate", "viol", "n_attack_closed", "n_closed"]].agg({"rate": "mean", "viol": "mean", "n_attack_closed": "sum", "n_closed": "sum"}).unstack()
    for o in ("RCC+", "RCC", "AP-RDC", "All links"):
        for k in ("rate", "viol"): d = (pr[k]["REGION"] - pr[k][o]).to_numpy(); P.append(["primary" if (o, k) == ("RCC+", "rate") else "secondary", o, {"rate": "closure rate", "viol": "certificate violations"}[k], d.mean(), *bootstrap_ci(d), sign_flip_p(d)])
        i = np.random.default_rng(1).integers(0, len(pr), (5000, len(pr))); q = lambda n: pr["n_attack_closed"][n].to_numpy()[i].sum(1) / pr["n_closed"][n].to_numpy()[i].sum(1); e = q("REGION") - q(o); e0 = pr["n_attack_closed"]["REGION"].sum() / pr["n_closed"]["REGION"].sum() - pr["n_attack_closed"][o].sum() / pr["n_closed"][o].sum(); P.append(["secondary", o, "attack share", e0, *np.quantile(e, [.025, .975]), min(1., 2 * min((e >= 0).mean(), (e <= 0).mean()) + 1 / 5000)])
    P = pd.DataFrame(P, columns=["role", "compared_with", "measure", "difference", "low", "high", "p"]); j = P.role == "secondary"; P.loc[j, "p_holm"] = holm(P.p[j]); P.to_csv(M / "exp20_paired.csv", index=False); ratio = float(pr["n_closed"]["REGION"].sum() / pr["n_closed"]["RCC+"].sum()); t5 = T[T.campaigns == 500].set_index("method").closure_rate
    V["C5_USEFUL"] = {"pass": bool(t5["REGION"] >= .5 * t5["RCC+"] and ratio >= .5), "ratio_exp19_at_500": float(t5["REGION"] / t5["RCC+"]), "ratio_exp20_matched_worlds": ratio}
    r = pd.read_csv(M / "exp22_optimiser.csv"); S = r.groupby(["observations", "eps"]).agg(runs=("gap", "size"), invalid=("invalid", "sum"), node_limit=("status", lambda x: int((x == "budget").sum())), gap_median=("gap", "median"), gap_max=("gap", "max"), nodes_median=("nodes", "median"), seconds_median=("seconds", "median"), seconds_max=("seconds", "max"), mb_max=("mb", "max")).reset_index(); S.to_csv(M / "exp22_summary.csv", index=False); nl = b[b.method == "REGION"]
    V["C6_OPTIMISER"] = {"pass": bool(r.invalid.sum() == 0 and nl.node_limit.sum() <= .05 * nl.solved.sum()), "invalid": int(r.invalid.sum()), "runs": len(r), "node_limit_share_exp19": float(nl.node_limit.sum() / nl.solved.sum()), "finite_set_below_continuous": float((r.best_found - r.finite_set)[r.eps == CFG["eps"]].mean())}
    E = c.drop_duplicates(["world", "replicate"]).groupby("world", sort=False)[["envelope_blocks", "outside_0.1", "outside_0.2", "outside_0.3", "outside_declared_true"]].sum(); E = E.div(E.envelope_blocks, axis=0).drop(columns="envelope_blocks"); E.to_csv(M / "exp20_envelope.csv")
    F = c.drop_duplicates(["training", "replicate"]).groupby("training", sort=False).agg(rejected=("fit_p", lambda x: (x < .01).mean()), n=("fit_p", "size")); F.to_csv(M / "exp20_fit_test.csv")
    q = c.groupby(["world", "method"], sort=False)[["brier", "log_loss", "ece"]].mean().dropna(); q.to_csv(M / "exp20_calibration.csv"); rc = []
    for (w, k), h in c[c.world.isin(ma) & c["c0.04"].notna()].groupby(["world", "method"], sort=False):
        for t in CFG["taus"]: rc.append([w, k, t, int(h[f"c{t}"].sum()), int(h[f"a{t}"].sum()), h[f"c{t}"].sum() / h.n.sum(), h[f"a{t}"].sum() / h[f"c{t}"].sum() if h[f"c{t}"].sum() else np.nan])
    pd.DataFrame(rc, columns=["world", "method", "tau", "closed", "attacks_closed", "closure_rate", "attack_share"]).to_csv(M / "exp20_risk_coverage.csv", index=False)
    x = pd.read_csv(M / "exp21_real.csv"); Y = x[x.n.notna()].groupby(["environment", "model_from", "method"], sort=False).agg(splits=("split", "size"), alerts=("n", "sum"), closed=("n_closed", "sum"), attacks_closed=("n_attack_closed", "sum"), certified=("certified_close", "sum"), no_region=("state", lambda s: int((s == "no region").sum())), rejected=("state", lambda s: int((s == "model rejected").sum()))).reset_index(); Y.to_csv(M / "exp21_summary.csv", index=False)
    (M / "exp18_22_decision.json").write_text(json.dumps(V, indent=1)); pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    for n, k in (("coverage", C), ("training size", T[["campaigns", "method", "closed", "attacks_closed", "attack_share", "share_high", "closure_rate", "violation_all", "violation_closed", "all_dominated", "inflation", "covered_among_closures", "seconds"]]), ("worlds", W[["world", "method", "closed", "attacks_closed", "attack_share", "share_high", "closure_rate", "violation_all", "violation_closed"]]), ("paired", P), ("envelope", E), ("fit test", F), ("optimiser", S), ("real", Y), ("calibration", q)): print("\n==", n); print(k.round(3).to_string())
    print(json.dumps(V, indent=1))


if __name__ == "__main__": main()
