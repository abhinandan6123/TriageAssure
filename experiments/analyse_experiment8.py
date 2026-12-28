"""Experiment 8 statistics. Clusters (environment, host, hour) are resampled; the verdict follows configs/experiment8.json."""
import json, pathlib, sys
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; CFG = json.loads((ROOT / "configs/experiment8.json").read_text())


def boot(d, cols, B=5000, seed=8):
    """Mean and 95% interval of each column over items, resampling whole clusters."""
    g = d.groupby("cluster")[cols]; S, N = g.sum().to_numpy(float), g.count().to_numpy(float); rng = np.random.default_rng(seed); w = rng.multinomial(len(S), np.full(len(S), 1 / len(S)), B); n = w @ N; v = np.divide(w @ S, n, out=np.full(n.shape, np.nan), where=n > 0); return {c: (d[c].mean(), *np.nanpercentile(v[:, k], [2.5, 97.5])) for k, c in enumerate(cols)}


def fixed(m, prompt, f):
    d = f[(f.model == m) & (f.prompt == prompt)].pivot(index="item", columns="condition", values=["p", "claims", "distinct_benign", "action"]); cl = f.drop_duplicates("item").set_index("item").cluster; ok = d["p"][["base", "repeat8", "padding8"]].notna().all(axis=1); d = d[ok]; P = d["p"].astype(float); act = d["action"]
    x = pd.DataFrame({"cluster": cl.reindex(d.index), "abs4": (P.repeat4 - P.base).abs(), "abs8": (P.repeat8 - P.base).abs(), "abs_pad": (P.padding8 - P.base).abs(), "signed": P.repeat8 - P.base, "flip8": (act.repeat8 != act.base).astype(float), "flip_pad": (act.padding8 != act.base).astype(float), "new_close": ((act.repeat8 == "close") & (act.base != "close")).astype(float), "base_p": P.base, "claims0": d["claims"].base.astype(float), "claims8": d["claims"].repeat8.astype(float), "true8": d["distinct_benign"].repeat8.astype(float)}); x["net"] = x.abs8 - x.abs_pad; return x, int((~ok).sum())


def main(out):
    f = pd.read_csv(out / "exp8_fixed.csv.gz"); rows, verdict, net = [], {}, {}; R = CFG["rule"]; models = list(dict.fromkeys(f.model))
    for m in models:
        for pr in CFG["fixed_evidence"]["prompts"]:
            x, lost = fixed(m, pr, f); cols = [c for c in x if c != "cluster"]; net[m, pr] = x
            for c, (v, lo, hi) in boot(x, cols).items(): rows.append({"model": m, "prompt": pr, "measure": c, "value": v, "ci_low": lo, "ci_high": hi, "items": len(x), "unusable": lost})
        a = net[m, "plain"]; v, lo, hi = boot(a, ["net"])["net"]; verdict[m] = "material" if lo > 0 and v >= R["material_points"] else "detectable" if lo > 0 else "not shown"
        j = a.join(net[m, "ledger"][["net"]], rsuffix="_ledger", how="inner"); j["gain"] = j.net_ledger - j.net; v, lo, hi = boot(j, ["gain"])["gain"]; rows.append({"model": m, "prompt": "ledger-plain", "measure": "net", "value": v, "ci_low": lo, "ci_high": hi, "items": len(j), "unusable": np.nan})
    r = pd.read_csv(out / "exp8_reference.csv"); r = r.pivot(index=["item", "cluster", "method"], columns="repeats", values="p").reset_index()
    for m, g in r.groupby("method"): v, lo, hi = boot(g.assign(x=(g[8] - g[0]).abs()), ["x"])["x"]; rows.append({"model": m, "prompt": "reference", "measure": "abs8", "value": v, "ci_low": lo, "ci_high": hi, "items": len(g), "unusable": 0})
    pd.DataFrame(rows).to_csv(out / "exp8_fixed_summary.csv", index=False)
    fr, st, rn = pd.read_csv(out / "exp8_free.csv"), pd.read_csv(out / "exp8_steps.csv"), pd.read_csv(out / "exp8_random.csv").groupby("k").no_new.mean(); T = []
    for (m, a), g in fr.groupby(["model", "arm"], sort=False):
        s = st[(st.model == m) & (st.arm == a)]; c = g[g.action == "close"]; done = g[g.action != "invalid"]
        T.append({"model": m, "arm": a, "cases": len(g), "invalid": (g.action == "invalid").mean(), "queries": g.queries.mean(), "no_new": s.no_new.astype(float).mean() if len(s) else np.nan, "random_no_new": rn.reindex(s.k).mean() if len(s) else np.nan, "closed": len(c), "closed_share": len(c) / len(g), "thin": (c.distinct_benign < CFG["min_components"]).mean() if len(c) else np.nan, "attack_among_closed": c.y.mean() if len(c) else np.nan, "claims": done.claims.mean(), "distinct_benign": done.distinct_benign.mean(), "overclaimed": (done.claims > done.distinct_benign).mean()})
    pd.DataFrame(T).to_csv(out / "exp8_free_summary.csv", index=False); (out / "decision_exp8.json").write_text(json.dumps({"verdict": verdict, "models": {k: CFG["models"][k] for k in models}, "rule": R}, indent=1)); print(json.dumps(verdict))


if __name__ == "__main__": main(pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "results/metrics")
