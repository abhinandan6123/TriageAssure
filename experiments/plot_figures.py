"""Every plotted value is read from results/metrics. Run after statistical_analysis.py."""
import json, os, pathlib
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = pathlib.Path(__file__).resolve().parents[1]; MET, FIG = pathlib.Path(os.environ.get("TA_METRICS", ROOT / "results/metrics")), pathlib.Path(os.environ.get("TA_FIGURES", ROOT / "results/figures"))
STYLE = {"M1": ("#8C8C8C", "s", "--", "M1 counts + aggregate"), "M2": ("#0072B2", "o", "-", "M2 counts + components"), "M3": ("#56A0C8", "^", ":", "M3 all features"), "M4": ("#C44E00", "D", "-", "M4 component likelihood")}
ARM = {"component-dvi": ("#0072B2", "o", "-", "Component DVI"), "hybrid": ("#C44E00", "D", "--", "Blind DVI selection, component risk"), "component-information": ("#555555", "s", "-.", "Most informative first"),
       "component-cheapest": ("#8C8C8C", "^", ":", "Cheapest first"), "component-fixed": ("#8C8C8C", "v", "--", "Fixed order"), "blind-dvi": ("#000000", "x", ":", "Blind DVI, blind risk")}


def style():
    plt.rcParams.update({"font.size": 9, "axes.labelsize": 9, "axes.titlesize": 9, "axes.titlelocation": "left", "legend.fontsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False,
                         "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight", "pdf.fonttype": 42})


def dependence():
    r = pd.read_csv(MET / "exp1_contrasts.csv"); r = r[r.study == "sweep"]; fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    for a, (g, t) in zip(ax, [("copy", "Simulator A: shared-cause copying"), ("copula", "Simulator B: Gaussian copula")]):
        a.axhline(0, color="k", lw=.7)
        for i, (m, (c, mk, ls, lab)) in enumerate(STYLE.items()):
            d = r[(r.generator == g) & (r.contrast == f"{m}-M0")].sort_values("rho"); x = d.rho + (i - 1.5) * .012
            a.errorbar(x, 1000 * d.mean_diff, yerr=1000 * np.array([d.mean_diff - d.ci_low, d.ci_high - d.mean_diff]), color=c, marker=mk, ls=ls, ms=4, lw=1.2, elinewidth=.8, label=lab)
        o = r[(r.generator == g) & (r.contrast == "M2-M0")].sort_values("rho"); a.plot(o.rho, -1000 * o.oracle_gap, color="k", ls=(0, (1, 1)), lw=1, label="Oracle (true structure)")
        a.set(title=t, xlabel="Same-activity correlation, ρ")
    ax[0].set_ylabel("Brier score change vs counts only\n(×10⁻³, lower = better)"); ax[0].legend(loc="lower left", fontsize=7); fig.tight_layout(); return fig


def edges():
    r = pd.read_csv(MET / "exp1_contrasts.csv"); g = pd.read_csv(MET / "exp1_graph_recovery.csv"); g = g[g.study == "edges"]
    p = r[(r.study == "sweep") & (r.generator == "copy") & (r.rho == .5)].assign(study="edges"); q = pd.read_csv(MET / "exp1_graph_recovery.csv").query("study=='sweep'").assign(study="edges")
    r = pd.concat([r[r.study == "edges"], p]); g = pd.concat([g, q])
    name = lambda s: {"true": "True grouping (reference)", "id_only": "Event id only", "entity_time": "Entity + time only", "union": "Id or entity + time", "same_host": "Same host (too loose)", "same_source": "Same source (wrong)"}.get(s.policy, f"Id first, IoU ≥ {s.iou:g}" + (" (primary)" if s.iou == .25 else ""))
    g = g.assign(name=g.apply(name, axis=1)).sort_values("component_f1"); fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=True); y = np.arange(len(g))
    ax[0].hlines(y, 0, g.component_f1, color="#CCCCCC", lw=1); ax[0].plot(g.component_f1, y, "ko", ms=4); ax[0].set(yticks=y, yticklabels=g.name, xlim=(0, 1.05), xlabel="Component recovery, pairwise F1", title="How well the rule recovers the truth")
    for m, off in (("M2", .13), ("M4", -.13)):
        c, mk, _, lab = STYLE[m]; d = r[r.contrast == f"{m}-M0"].set_index(["policy", "iou"]).loc[[(a, b) for a, b in zip(g.policy, g.iou)]]
        ax[1].errorbar(-1000 * d.mean_diff, y + off, xerr=1000 * np.array([d.ci_high - d.mean_diff, d.mean_diff - d.ci_low]), fmt=mk, color=c, ms=4, elinewidth=.8, label=lab)
    ax[1].axvline(0, color="k", lw=.7); ax[1].set(xlabel="Brier improvement over counts only (×10⁻³)", title="What that recovery is worth"); ax[1].legend(loc="lower right", fontsize=7); fig.tight_layout(); return fig


def reliability():
    P = pd.read_csv(MET / "exp1_predictions.csv.gz"); P = P[P.rho == .5]; fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.6), sharey=True)
    for a, m, t in zip(ax, ("M0", "M2", "M4"), ("M0 counts only", "M2 counts + components", "M4 component likelihood")):
        b = pd.qcut(P[m].rank(method="first"), 12, labels=False); d = P.groupby(b).agg(x=(m, "mean"), y=("y", "mean"), n=("y", "size")); se = 1.96 * np.sqrt(d.y * (1 - d.y) / d.n)
        a.plot([0, 1], [0, 1], color="#999999", lw=.8); a.errorbar(d.x, d.y, yerr=se, fmt="o-", ms=3, lw=1, color="k", elinewidth=.8); a.set(title=t, xlabel="Predicted attack probability", xlim=(-.03, 1.03), ylim=(-.03, 1.03))
    ax[0].set_ylabel("Observed attack rate"); fig.tight_layout(); return fig


def matched_cost():
    m = pd.read_csv(MET / "exp2_matched_replicates.csv.gz"); m = m[(m.rho == .5) & (m.matched_on == "fdr") & (m.level == .05) & (m.metric == "cost")]
    w = m.pivot_table(index=["budget", "replicate"], columns="arm", values="value"); fig, ax = plt.subplots(figsize=(7.2, 3.1)); B = sorted(m.budget.unique()); from_ = "component-information"
    arms = ["component-dvi", "hybrid", "component-cheapest", "component-fixed", "blind-dvi"]; rng = np.random.default_rng(0)
    for i, a in enumerate(arms):
        c, mk, _, lab = ARM[a]
        for j, b in enumerate(B):
            d = (100 * (w.loc[b][a] / w.loc[b][from_] - 1)).dropna().to_numpy()
            if len(d) < 10: continue
            bs = d[rng.integers(0, len(d), (5000, len(d)))].mean(1); ax.errorbar(j + (i - 2) * .13, d.mean(), yerr=[[d.mean() - np.quantile(bs, .025)], [np.quantile(bs, .975) - d.mean()]], fmt=mk, color=c, ms=5, elinewidth=.9, label=lab if j == len(B) - 1 else None)
    ax.axhline(0, color="k", lw=.7); ax.axhline(-10, color="#999999", lw=.8, ls="--"); ax.set(xticks=range(len(B)), xticklabels=[f"{b:g}" for b in B], xlabel="Investigation budget (standard-query equivalents)", ylabel="Cost vs most-informative-first (%)", title="Cost at a matched 5% false dismissal rate; dashed line = pre-declared 10% saving")
    ax.legend(ncols=3, loc="upper center", bbox_to_anchor=(.5, -.2), fontsize=8); fig.tight_layout(); return fig


def pareto():
    s = pd.read_csv(MET / "exp2_tau_sweep.csv.gz"); s = s[s.rho == .5].groupby(["budget", "arm", "tau_D"])[["fdr", "cost", "escalation_load"]].mean().reset_index(); fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=True); B = 10.0
    for a_, (c, mk, ls, lab) in list(ARM.items()) + [("oracle", ("#A0A0A0", None, "-", "Oracle (simulation reference)"))]:
        d = s[(s.budget == B) & (s.arm == a_)].sort_values("tau_D"); f = d[np.isclose(d.tau_D, .04)]
        for x, k in ((ax[0], "cost"), (ax[1], "escalation_load")):
            x.plot(d[k], 100 * d.fdr, color=c, ls=ls, lw=1.2, label=lab); x.plot(f[k], 100 * f.fdr, marker=mk or "*", color=c, ms=6)
    ax[0].set(xlabel="Mean investigation cost per alert", ylabel="False dismissal rate (%)", ylim=(0, 15), title="Safety against cost"); ax[1].set(xlabel="Escalation load (share of alerts)", title="Safety against analyst workload")
    h, l = ax[0].get_legend_handles_labels(); fig.tight_layout(); fig.legend(h, l, ncols=4, loc="upper center", bbox_to_anchor=(.5, .02), fontsize=7.5); return fig


def concept():
    """Same counts, different structure. The two posteriors are computed, not drawn by hand."""
    import sys; sys.path.insert(0, str(ROOT / "src")); from triage_assure import simulator as S; from triage_assure.risk_model import LatentClassModel; from triage_assure.evidence import BEN
    W = np.full((2, 2, 1, 4), 1e-300); W[:, 0, 0, 1] = W[:, 1, 0, 0] = 1.0; m = LatentClassModel(np.log(W), np.log(S.THETA), float(np.log(S.PRIOR / (1 - S.PRIOR)))); o = np.full((1, 3), BEN); t = np.zeros(3, int)
    q = [float(1 / (1 + np.exp(-m.posterior_logit(o, np.array([l]), t)[0]))) for l in ([0, 1, 2], [0, 0, 0])]; fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.5))
    for a, title, v, dec, one in zip(ax, ("Three separate activities", "One activity, returned three times"), q, ("below 0.04: may close", "above 0.04: must not close"), (False, True)):
        for i in range(3):
            x = .2 + .3 * i; a.add_patch(plt.Circle((x, .42), .07, fc="white", ec="k", lw=1.2)); a.text(x, .42, "B", ha="center", va="center"); z = .5 if one else x
            if one is False or i == 1: a.add_patch(plt.Rectangle((z - .07, .76), .14, .13, fc="#D9D9D9", ec="k", lw=.8)); a.text(z, .825, "event", ha="center", va="center", fontsize=8)
            a.plot([z, x], [.76, .495], color="k", lw=.8)
        a.set(xlim=(0, 1), ylim=(.0, 1.0), title=title); a.set_aspect("auto"); a.axis("off"); a.text(.5, .14, f"Attack probability {v:.3f}\n{dec}", ha="center", va="center")
    fig.tight_layout(); return fig


def transfer():
    d = pd.read_csv(MET / "exp3_replicates.csv"); d = d[(d.generator == "copy") & (d.source == "diverse")]; fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0)); L = {"M0": ("#000000", "x", "M0 counts only"), "M2": ("#0072B2", "o", "M2 counts + components"), "M4": ("#C44E00", "D", "M4 component likelihood"), "oracle": ("#8C8C8C", "s", "Oracle")}
    rng = np.random.default_rng(0)
    for a, e, yl in ((ax[0], "fdr", "False dismissal rate (%)"), (ax[1], "attack_share_dismissed", "Attacks among closed alerts (%)")):
        for i, (m, (c, mk, lab)) in enumerate(L.items()):
            for t, ls in (("diverse", ":"), ("redundant", "-")):
                g = d[(d.model == m) & (d.target == t)].groupby("rho")[e]; x = np.array(sorted(d.rho.unique())); y = 100 * g.mean().to_numpy(); B = [np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(2000)]) * 100 for v in (g.get_group(r).dropna().to_numpy() for r in x)]
                a.errorbar(x + (i - 1.5) * .008, y, yerr=[y - [np.quantile(b, .025) for b in B], [np.quantile(b, .975) for b in B] - y], color=c, marker=mk, ls=ls, ms=4, lw=1.2, elinewidth=.8, label=lab if ls == "-" else None, mfc="white" if ls == ":" else c)
        a.set(xlabel="Same-activity correlation, ρ", ylabel=yl, xticks=x, ylim=(0, None))
    ax[1].axhline(4, color="k", lw=.7, ls="--"); ax[1].text(.55, 3.6, "closure threshold 4%", fontsize=8); ax[0].set_title("Solid: redundant deployment; dotted: matched"); ax[1].set_title("Is the closure promise kept?")
    h, l = ax[0].get_legend_handles_labels(); fig.tight_layout(); fig.legend(h, l, ncols=4, loc="upper center", bbox_to_anchor=(.5, .02), fontsize=8); return fig


def real_alerts():
    d = pd.read_csv(MET / "exp4_dependence.csv"); d = d[d.policy == "shared_record"].sort_values("scenario"); s = pd.read_csv(MET / "exp4_summary.csv"); w = s[s.policy == "shared_record"].pivot(index="scenario", columns="model", values="brier").loc[d.scenario]; y = np.arange(len(d)); fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0), sharey=True)
    ax[0].plot(d.linked_corr, y, "o", color="#C44E00", label="Shared a record"); ax[0].plot(d.unlinked_corr, y, "s", color="#555555", mfc="white", label="No shared record"); ax[0].axvline(0, color="k", lw=.7); ax[0].set(yticks=y, yticklabels=d.scenario, xlabel="Residual correlation given the label", title="Dependence between query results"); ax[0].legend(fontsize=7)
    for m in ("M2", "M4"): c, mk, _, lab = STYLE[m]; ax[1].plot(1000 * (w[m] - w.M0), y, mk, color=c, label=lab)
    ax[1].axvline(0, color="k", lw=.7); ax[1].set(xlabel="Brier change vs counts only (×10⁻³)", title="Held-out scenario"); ax[1].legend(fontsize=7); fig.tight_layout(); return fig


NEW = {"M0": ("#000000", "x", ":", "Counts (M0)"), "AUG-M2": ("#7A7A7A", "^", "--", "Augmented training"), "KISH": ("#9A9A9A", "v", "-.", "Design-effect discount"), "DEDUP": ("#0072B2", "s", "--", "One vote per component"), "M4": ("#E69F00", "P", "-", "Component likelihood (M4)"), "COARSE": ("#009E73", "h", "-.", "All possible links"), "AVERAGE": ("#7B4EA3", "<", "--", "Linkage averaging"), "RCC": ("#C44E00", "D", "-", "Robust closure (RCC)"), "RCC+": ("#8C2D04", "d", ":", "RCC+"), "oracle": ("#B8B8B8", "o", "-", "Oracle")}


def redundancy():
    d = pd.read_csv(MET / "exp9_levels.csv"); d = d[(d.generator == "copy") & (d.rho == .75)]; fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0))
    for m in ("M0", "AUG-M2", "AVERAGE", "DEDUP", "COARSE", "RCC", "RCC+", "oracle"):
        c, mk, ls, lab = NEW[m]; g = d[d.method == m].sort_values("obs_per_activity"); y = 100 * g.attack_share
        ax[0].errorbar(g.obs_per_activity, y, yerr=[y - 100 * g.ci_low, 100 * g.ci_high - y], color=c, marker=mk, ls=ls, ms=4, lw=1.2, elinewidth=.7, label=lab); ax[1].plot(g.obs_per_activity, 100 * g.closed_share, color=c, marker=mk, ls=ls, ms=4, lw=1.2)
    ax[0].axhline(4, color="k", lw=.7, ls=(0, (5, 3))); ax[0].text(1.45, 4.12, "threshold 4%", fontsize=7); ax[0].set(xlabel="Queries per underlying activity", ylabel="Attacks among closed alerts (%)", ylim=(0, None), title="Safety"); ax[1].set(xlabel="Queries per underlying activity", ylabel="Alerts closed (%)", ylim=(0, None), title="Usefulness")
    h, l = ax[0].get_legend_handles_labels(); fig.tight_layout(); fig.legend(h, l, ncols=4, loc="upper center", bbox_to_anchor=(.5, .02), fontsize=7.5); return fig


def agent_metadata():
    a = pd.read_csv(MET / "exp9_agent.csv"); a = a[(a.rho == .75) & (a.alpha == .5)]; e = pd.read_csv(MET / "exp6_summary.csv"); fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.0))
    for m in ("M0", "AUG-M2", "AVERAGE", "DEDUP", "COARSE", "M4", "RCC", "RCC+", "oracle"):
        c, mk, ls, lab = NEW[m]; p = a[a.method == m].iloc[0]
        y = 100 * p.attack_share; ax[0].errorbar(100 * p.closed_share, y, yerr=[[y - 100 * p.ci_low], [100 * p.ci_high - y]], fmt=mk if mk != "x" else "o", color=c, ms=5, elinewidth=.8, label=lab)
    ax[0].axhline(4, color="k", lw=.7, ls=(0, (5, 3))); ax[0].set(xlabel="Alerts closed (%)", ylabel="Attacks among closed alerts (%)", ylim=(0, None), xlim=(0, 70), title="Agent that keeps asking")
    for m in ("M0", "AVERAGE", "DEDUP", "COARSE", "M4", "RCC", "RCC+"):
        c, mk, ls, lab = NEW[m]; g = e[(e.method == m) & (e.p_id == .3)].sort_values("host_noise"); y = 100 * g.attack_share; ax[1].errorbar(100 * g.host_noise, y, yerr=[y - 100 * g.ci_low, 100 * g.ci_high - y], color=c, marker=mk if mk != "x" else "o", ls=ls, ms=4, lw=1.2, elinewidth=.8)
    ax[1].axhline(4, color="k", lw=.7, ls=(0, (5, 3))); ax[1].set(xlabel="Queries naming a wrong host (%)", ylim=(0, None), xticks=[0, 10, 30], title="Degraded metadata, 30% of ids visible")
    h, l = ax[0].get_legend_handles_labels(); fig.tight_layout(); fig.legend(h, l, ncols=4, loc="upper center", bbox_to_anchor=(.5, .02), fontsize=7.5); return fig


def real_repeats():
    n = pd.read_csv(MET / "exp7_novelty.csv"); c = pd.read_csv(MET / "exp7_contrasts.csv"); c = c[(c.endpoint == "move") & ~c.method.str.contains("RCC-")].sort_values("value"); fig, ax = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw={"width_ratios": [1, 1.05]})
    for (e, g), (col, mk, ls) in zip(n.groupby("environment"), (("#000000", "o", "-"), ("#0072B2", "s", "--"), ("#C44E00", "D", "-."), ("#7A7A7A", "^", ":"))): g = g[g.answers >= 20]; ax[0].plot(g.k, 100 * g.no_new_record, color=col, marker=mk, ls=ls, ms=3.5, lw=1.2, label=e)
    ax[0].set(xlabel="Position of the query in the investigation", ylabel="Answers with no new event (%)", ylim=(0, None), title="Distinct questions, repeated evidence"); ax[0].legend(fontsize=7)
    y = np.arange(len(c)); nm = {"GBM": "Gradient boosting", "M2": "Counts + components (M2)", **{k: v[3] for k, v in NEW.items()}}; ax[1].errorbar(c.value, y, xerr=[c.value - c.ci_low, c.ci_high - c.value], fmt="ko", ms=4, elinewidth=.8); ax[1].set(yticks=y, yticklabels=[nm[m] for m in c.method], xlim=(0, None), xlabel="Mean movement of log-odds", title="Eight repeats, no new evidence"); fig.tight_layout(); return fig



def llm_agents():
    s = pd.read_csv(MET / "exp8_fixed_summary.csv"); st = pd.read_csv(MET / "exp8_steps.csv"); rn = pd.read_csv(MET / "exp8_random.csv").groupby("k").no_new.mean(); names = json.loads((MET / "decision_exp8.json").read_text())["models"]; lab = {k: v.split("/")[-1] for k, v in names.items()}
    rows = [(f"{lab[m]}, {p}", s[(s.model == m) & (s.prompt == p)].set_index("measure")) for m in lab for p in ("plain", "ledger")] + [(n, s[(s.model == m) & (s.prompt == "reference")].set_index("measure")) for m, n in (("M0", "Counts (M0)"), ("DEDUP", "One vote per component"), ("RCC", "Robust closure (RCC)"))]
    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.1), gridspec_kw={"width_ratios": [1.05, 1]})
    for i, (n, g) in enumerate(rows[::-1]):
        for c, col, mk, dy, l in (("abs8", "#C44E00", "D", .12, "Eight repeats, no new event"), ("abs_pad", "#7A7A7A", "o", -.12, "Neutral log entries")):
            if c in g.index: v = g.loc[c]; ax[0].errorbar(v.value, i + dy, xerr=[[v.value - v.ci_low], [v.ci_high - v.value]], fmt=mk, color=col, ms=4, elinewidth=.8, label=l if i == len(rows) - 1 else None)
    ax[0].set(yticks=range(len(rows)), yticklabels=[r[0] for r in rows[::-1]], xlim=(0, None), xlabel="Mean change of attack probability (points)", title="Same evidence, more text"); ax[0].legend(fontsize=7, loc="upper center", bbox_to_anchor=(.3, -.2), ncol=2, columnspacing=1, handletextpad=.3)
    for (m, n), (col, mk) in zip(lab.items(), (("#000000", "o"), ("#0072B2", "s"))):
        for a, ls in (("plain", "-"), ("ledger", "--")): g = st[(st.model == m) & (st.arm == a)].groupby("k").no_new.agg(["mean", "size"]); g = g[g["size"] >= 15]; ax[1].plot(g.index, 100 * g["mean"], color=col, marker=mk, ls=ls, ms=3.5, lw=1.2, label=f"{n}, {a}")
    ax[1].plot(rn.index, 100 * rn, color="#8C8C8C", ls=":", marker="^", ms=3.5, lw=1.2, label="Random questions"); ax[1].set(xlabel="Position of the query in the investigation", ylabel="Answers with no new event (%)", ylim=(0, None), title="Questions chosen by the model"); ax[1].legend(fontsize=6.5); fig.tight_layout(); return fig


FIGURES = {"fig1_dependence_sweep": dependence, "fig2_edge_rules": edges, "fig3_reliability": reliability, "fig4_cost_at_matched_safety": matched_cost, "fig5_safety_frontier": pareto, "fig6_concept": concept, "fig7_redundancy_shift": transfer, "fig8_real_alerts": real_alerts, "fig9_redundancy_levels": redundancy, "fig10_agent_metadata": agent_metadata, "fig11_real_repeats": real_repeats, "fig12_llm_agents": llm_agents}
if __name__ == "__main__":
    style(); FIG.mkdir(exist_ok=True)
    for k, f in FIGURES.items():
        try: fig = f()
        except FileNotFoundError as e: print(k, "skipped: needs", pathlib.Path(e.filename).name); continue
        [fig.savefig(FIG / f"{k}.{e}") for e in ("png", "pdf")]; plt.close(fig); print(k)
