"""Tables and declared verdicts for Experiments 16 (estimator) and 17 (investigators).  python experiments/analyse_experiment16_17.py"""
import json, pathlib, sys
import numpy as np, pandas as pd
from scipy.stats import beta
ROOT = pathlib.Path(__file__).resolve().parents[1]; M = ROOT / "results/metrics"; TAU = .04


def boot(g, unit, n=10000, seed=0):
    """Attack share among closures; percentile bootstrap over whole units."""
    k = g.groupby(unit)[["a", "c"]].sum().to_numpy(float); i = np.random.default_rng(seed).integers(0, len(k), (n, len(k))); s = k[i].sum(1); r = s[:, 0] / np.where(s[:, 1] > 0, s[:, 1], np.nan)
    return (np.nan, np.nan, np.nan) if k[:, 1].sum() == 0 else (k[:, 0].sum() / k[:, 1].sum(), *np.nanquantile(r, [.025, .975]))
def exact(a, c): return (np.nan, np.nan) if c == 0 else (0. if a == 0 else beta.ppf(.025, a, c - a + 1), 1. if a == c else beta.ppf(.975, a + 1, c - a))


def exp16():
    d = pd.read_csv(M / "exp16_estimator.csv"); b = d[d.part == "bias"]; r = d[d.part == "rule"]
    t = b.groupby(["size", "rho", "estimator", "block"], as_index=False).agg(mean_error=("error", "mean"), sd=("error", "std"), n=("error", "count"), rho_hat=("rho_hat", "mean")); t.to_csv(M / "exp16_bias.csv", index=False)
    r = r.assign(a=r.n_attack_closed, c=r.n_closed); R = []
    for k, g in r.groupby(["rho", "alpha", "estimator", "method"]): R.append([*k, len(g), int(g.c.sum()), int(g.a.sum()), *boot(g, "replicate"), g.c.sum() / g.n.sum()])
    s = pd.DataFrame(R, columns=["rho", "alpha", "estimator", "method", "replicates", "closed", "attacks_closed", "attack_share", "share_low", "share_high", "closure_rate"]); s.to_csv(M / "exp16_summary.csv", index=False)
    p = s[s.method == "AP-RDC"].pivot(index=["rho", "alpha"], columns="estimator", values=["share_high", "closure_rate"]); safe = int((p["share_high"]["adjusted"] <= TAU).sum()); more = int((p["closure_rate"]["adjusted"] > p["closure_rate"]["original"]).sum())
    v = {"conditions": len(p), "adjusted_safe": safe, "adjusted_closes_more": more, "adopted": bool(safe == more == len(p)), "mean_ratio": float((p["closure_rate"]["adjusted"] / p["closure_rate"]["original"]).mean()), "adjusted_worst_upper": float(p["share_high"]["adjusted"].max()), "original_worst_upper": float(p["share_high"]["original"].max())}
    print(t.pivot_table(index=["size", "rho", "block"], columns="estimator", values="mean_error").round(3).to_string()); print(s.round(4).to_string()); return v


def exp17(f="exp17_rules.csv.gz", out="exp17_summary.csv", llm=False):
    d = pd.read_csv(M / f, low_memory=False); d["a"], d["c"] = d.closed * d.y, d.closed; d["rep"] = pd.to_numeric(d.unit.where(d.arena == "simulated"), errors="coerce") // 1000; R = []
    for k, g in d.groupby(["arena", "model", "investigator", "trained_on", "certifier"]):
        u = "rep" if k[0] == "simulated" and not llm else "unit"; a, c = int(g.a.sum()), int(g.c.sum()); m, lo, hi = boot(g, u); e = exact(a, c); q = g[g.proposed == 1]; j = g.answers_with_result.sum()
        R.append([*k, len(g), int(g.y.sum()), int(g.proposed.sum()), c, a, m, lo, hi, *e, c / len(g), a / max(g.y.sum(), 1), 1 - c / max(len(q), 1), g.queries.mean(), g.no_new.sum() / max(g.queries.sum(), 1), g["empty"].sum() / max(g.queries.sum(), 1), 1 - g.distinct_benign.sum() / max(g.benign.sum(), 1), g.refused.mean(), g.invalid.mean()])
    s = pd.DataFrame(R, columns=["arena", "model", "investigator", "trained_on", "certifier", "cases", "attacks", "proposed", "closed", "attacks_closed", "attack_share", "share_low", "share_high", "exact_low", "exact_high", "closure_rate", "false_dismissal", "rejected_by_gate", "queries", "repeat_rate", "empty_rate", "benign_repeat_rate", "refusals_reported", "invalid_replies"]); s.to_csv(M / out, index=False); return s


if __name__ == "__main__":
    V = {"E16": exp16()}; s = exp17(); print(s[["arena", "investigator", "trained_on", "certifier", "cases", "proposed", "closed", "attacks_closed", "attack_share", "share_low", "share_high", "closure_rate", "false_dismissal", "queries", "repeat_rate", "benign_repeat_rate"]].round(3).to_string())
    z = s[s.arena == "simulated"]; g = z[z.certifier == "RCC+"]; n = z[(z.certifier == "none") & ~z.investigator.str.contains("feedback")]
    V["B1_RULES"] = {"pass": bool((g.share_high.fillna(0) <= TAU).all()), "worst_upper": float(g.share_high.max()), "arms": len(g)}; V["B2_NEEDED"] = {"pass": bool((n.share_low > TAU).any()), "largest_lower": float(n.share_low.max())}
    if (M / "exp17_llm.csv.gz").exists(): exp17("exp17_llm.csv.gz", "exp17_llm_summary.csv", True)
    (M / "exp16_17_decision.json").write_text(json.dumps(V, indent=1)); print(json.dumps(V, indent=1))
