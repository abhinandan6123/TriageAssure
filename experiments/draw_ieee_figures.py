"""Figures of the IEEE version. Diagrams are drawn here; every plotted number is read from results/metrics or computed by the package."""
import pathlib, sys
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src")]; M, F = ROOT / "results/metrics", ROOT / "results/figures_ieee"; F.mkdir(exist_ok=True)
INK, GREY = "#1F2A37", "#5B6673"; C = {"blue": ("#1D5FA8", "#E6EFF9"), "amber": ("#A85B00", "#FCEFDD"), "violet": ("#6A4C9C", "#EFEAF7"), "green": ("#2B7A4B", "#E4F3EA"), "red": ("#B3261E", "#FBE7E5"), "grey": ("#5B6673", "#F1F3F5")}
def style(): plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "DejaVu Sans"], "mathtext.fontset": "dejavusans", "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "axes.titlelocation": "left", "legend.fontsize": 7, "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "savefig.dpi": 300, "pdf.fonttype": 42, "axes.linewidth": .7})
def canvas(w, h): fig = plt.figure(figsize=(w, h)); ax = fig.add_axes([0, 0, 1, 1]); ax.set(xlim=(0, w), ylim=(0, h)); ax.axis("off"); return fig, ax
def box(ax, x, y, w, h, title, body, col, z=2):
    e, f = C[col]; ax.add_patch(FancyBboxPatch((x + .025, y - .03), w, h, boxstyle="round,pad=0,rounding_size=.07", fc="#00000012", ec="none", zorder=z - .5)); ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=.07", fc=f, ec=e, lw=1, zorder=z))
    ax.text(x + w / 2, y + h - .09, title, ha="center", va="top", fontsize=8, fontweight="bold", color=e, zorder=z + 1, linespacing=1.05); ax.text(x + w / 2, y + .09, body, ha="center", va="bottom", fontsize=7, color=INK, zorder=z + 1, linespacing=1.15)
def arrow(ax, a, b, col=INK, rad=0., ls="-", lw=1.1, z=3): ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8, lw=lw, color=col, linestyle=ls, connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0, zorder=z))
def poly(ax, P, col=INK, ls="-", lw=1.1): X = np.array(P); ax.plot(X[:-1, 0], X[:-1, 1], color=col, lw=lw, ls=ls, zorder=1.5, solid_capstyle="butt"); arrow(ax, X[-2], X[-1], col, ls=ls, lw=lw)
def icon(ax, kind, x, y, col, k=1.):
    """Small line drawings built from basic shapes."""
    e = C[col][0]; L = lambda P, **q: ax.plot(*np.array(P).T, color=e, lw=1.1, zorder=5, solid_capstyle="round", **q); r = .13 * k
    if kind == "alert": ax.add_patch(Polygon([(x - r, y - r * .8), (x + r, y - r * .8), (x, y + r)], closed=True, fc="white", ec=e, lw=1.1, zorder=5, joinstyle="round")); ax.text(x, y - r * .12, "!", ha="center", va="center", fontsize=8, fontweight="bold", color=e, zorder=6)
    if kind == "search": ax.add_patch(Circle((x - .03, y + .03), r * .72, fc="white", ec=e, lw=1.3, zorder=5)); L([(x + .045, y - .045), (x + .14, y - .13)])
    if kind == "rows": [(ax.add_patch(Rectangle((x - .17, y + d), .34, .065, fc="white", ec=e, lw=.9, zorder=5)), ax.add_patch(Circle((x - .12, y + d + .032), .014, fc=e, ec="none", zorder=6))) for d in (-.12, -.035, .05)]
    if kind == "sets": ax.add_patch(Ellipse((x, y), .56, .28, fc="white", ec=e, lw=1, ls="--", zorder=5)); ax.add_patch(Ellipse((x - .09, y), .27, .17, fc=C[col][1], ec=e, lw=1, zorder=6)); ax.scatter([x - .15, x - .04, x + .11, x + .19], [y] * 4, s=5, color=e, zorder=7)
    if kind == "meter": ax.add_patch(Rectangle((x - .24, y - .05), .48, .10, fc="white", ec=e, lw=1, zorder=5)); ax.add_patch(Rectangle((x - .24, y - .05), .29, .10, fc=e, ec="none", zorder=6)); L([(x + .16, y - .09), (x + .16, y + .09)])


def tag(ax, s, x=.0, y=1.02): ax.text(x, y, s, transform=ax.transAxes, fontsize=9, fontweight="bold", va="bottom", ha="left")


def workflow():
    fig, ax = canvas(7.16, 3.18); y, h = 1.24, 1.16; X = [(.06, .92, "Alert", "detector record,\nhost, time", "blue"), (1.17, 1.22, "Investigator", "rule, language\nmodel or analyst;\nproposes closure", "blue"), (2.60, 1.12, "Evidence record", "outcome, event ids,\nhost and window\nof every answer", "amber"), (3.93, 1.18, "Bracket and\nworst case", "all groupings the\nlinks allow, all\nfitted parameters", "violet"), (5.32, .86, "Risk\nbudget", "mean certified\nrisk ≤ 4%", "violet")]
    for x, w, t, b, c in X: box(ax, x, y, w, h, t, b, c)
    for k, (x, w, *_, c), dy in zip(("alert", "search", "rows", "sets", "meter"), X, (.52, .60, .60, .565, .50)): icon(ax, k, x + w / 2, y + dy, c)
    for (x, w, *_), (x2, *_) in zip(X[:-1], X[1:]): arrow(ax, (x + w + .02, y + h / 2), (x2 - .02, y + h / 2))
    box(ax, 6.36, 2.00, .68, .40, "Close", "certified", "green"); box(ax, 6.36, 1.24, .68, .40, "Escalate", "to analyst", "red"); arrow(ax, (6.20, 2.02), (6.34, 2.18), C["green"][0]); arrow(ax, (6.20, 1.62), (6.34, 1.46), C["red"][0])
    box(ax, 1.17, .42, 1.22, .42, "Telemetry", "endpoint, network, logs", "grey"); arrow(ax, (1.62, y - .03), (1.62, .87), GREY); arrow(ax, (1.96, .87), (1.96, y - .03), GREY); ax.text(1.57, 1.04, "ask", fontsize=7, ha="right", va="center", color=GREY); ax.text(2.01, 1.04, "answer", fontsize=7, ha="left", va="center", color=GREY)
    poly(ax, [(4.52, y + h + .02), (4.52, 2.66), (1.78, 2.66), (1.78, y + h + .03)], C["violet"][0], "--"); ax.text(3.15, 2.70, "closure refused: ask about something separate", fontsize=7, ha="center", va="bottom", color=C["violet"][0])
    box(ax, 3.93, .42, 2.25, .42, "Audit of sampled closures", "refit locally; stop closing if risk > 4%", "green"); poly(ax, [(7.05, 2.20), (7.11, 2.20), (7.11, .63), (6.20, .63)], C["green"][0], "--"); arrow(ax, (4.52, .87), (4.52, y - .03), C["green"][0], ls="--")
    for a, b, t, c in ((.06, .98, "INTAKE", "blue"), (1.17, 2.39, "INVESTIGATION", "blue"), (2.60, 3.72, "RECORD", "amber"), (3.93, 6.18, "CERTIFICATION", "violet"), (6.36, 7.04, "DECISION", "green")): ax.plot([a, a, b, b], [2.93, 2.98, 2.98, 2.93], color=C[c][0], lw=1); ax.text((a + b) / 2, 3.01, t, fontsize=7, fontweight="bold", ha="center", va="bottom", color=C[c][0])
    ax.text(.06, .10, "The certification engine reads only the evidence record, never the investigator's words. Solid: every alert. Dashed: feedback.", fontsize=7, color=GREY, va="bottom"); return fig


def uncertainty():
    fig = plt.figure(figsize=(7.16, 2.05)); a = fig.add_axes([.005, .0, .33, .90]); b = fig.add_axes([.355, .0, .27, .90]); c = fig.add_axes([.70, .20, .275, .66]); [fig.text(x, .985, t, fontsize=8, va="top") for x, t in ((.008, "(a) Which answers describe one activity?"), (.37, "(b) How wrong is the evidence model?"), (.655, "(c) What an allowance costs"))]
    a.set(xlim=(0, 3), ylim=(0, 2.45)); a.axis("off")
    a.add_patch(Ellipse((1.5, 1.28), 2.75, 1.62, fc=C["violet"][1], ec=C["violet"][0], lw=1)); a.text(1.5, 2.17, "groupings the links allow, $\\mathcal{H}$", ha="center", fontsize=7, color=C["violet"][0])
    for x, y, g, t, col in ((.62, 1.35, [(0,), (1,), (2,), (3,)], "certain links\nonly", INK), (1.5, 1.35, [(0, 1), (2,), (3,)], "true grouping\n(unknown)", INK), (2.38, 1.35, [(0, 1, 2, 3)], "least\nfavourable", C["red"][0])):
        P = np.array([[-.13, .13], [.13, .13], [-.13, -.13], [.13, -.13]])
        for q in g: d = P[list(q)] + [x, y + .12]; lo, hi = d.min(0) - .09, d.max(0) + .09; a.add_patch(FancyBboxPatch(lo, *(hi - lo), boxstyle="round,pad=0,rounding_size=.08", fc="white", ec=col, lw=.9))
        a.scatter(*(P + [x, y + .12]).T, s=9, color=C["green"][0], zorder=4); a.text(x, y - .23, t, ha="center", va="top", fontsize=7, color=col, linespacing=1.05)
    a.text(1.5, .10, "RCC decides with the least favourable one", ha="center", fontsize=7, color=INK)
    b.set(xlim=(0, 2.6), ylim=(.05, 2.45), aspect="equal"); b.axis("off"); o = (1.22, 1.30); b.add_patch(Circle(o, .86, fc=C["amber"][1], ec=C["amber"][0], lw=1)); b.scatter(*o, s=26, color=C["blue"][0], zorder=4); b.text(o[0], o[1] - .11, "fitted model", ha="center", va="top", fontsize=7, color=C["blue"][0]); b.plot([o[0], o[0] - .86], [o[1]] * 2, color=C["amber"][0], lw=1); b.text(o[0] - .45, o[1] + .05, "$\\delta$", fontsize=9, ha="center", color=C["amber"][0])
    b.scatter(1.52, 1.78, s=26, color=C["green"][0], zorder=4); b.text(1.46, 1.83, "covered", fontsize=7, ha="right", va="bottom", color=C["green"][0]); b.scatter(2.22, 1.90, s=26, marker="X", color=C["red"][0], zorder=4); b.text(2.22, 2.0, "after a shift", fontsize=7, ha="center", va="bottom", color=C["red"][0]); b.text(1.3, .10, "each block may be wrong by $2\\delta$", ha="center", fontsize=7)
    t = pd.read_csv(M / "exp13_summary.csv"); t = t[t.scenario.str.startswith("S0")].set_index("method"); d = [0, .1, .2, .3]; v = [100 * t.closure_rate[f"AP-RDC, delta {x:g}"] for x in d]; c.plot(d, v, "-o", color=C["amber"][0], ms=4, lw=1.3); c.set(xlabel="Allowance $\\delta$", ylabel="Alerts closed (%)", ylim=(0, 21), xlim=(-.02, .325), xticks=d)
    for x, z in zip(d, v): c.annotate(f"{z:.1f}" if z >= .1 else "<0.1", (x, z), (4, 4) if x < .3 else (-3, 6), textcoords="offset points", fontsize=7, ha="left" if x < .3 else "center")
    return fig


def attack_graph():
    from triage_assure import risk_model as R, simulator as S; from triage_assure.certify import block_phi
    from scipy.special import expit; m = R.oracle_model(S.SimConfig(rho=.75)); f = lambda *k: 100 * expit(m.prior_logit + block_phi(m, np.array(k)).sum()); val = [("Four independent\nresults", f(*[(0, 1, 0)] * 4)), ("Certain links\nonly", f((0, 2, 0), (0, 1, 0), (0, 1, 0))), ("Least favourable\ngrouping (RCC)", f((0, 4, 0)))]
    fig = plt.figure(figsize=(7.16, 2.3)); a = fig.add_axes([0, 0, .43, .92]); b = fig.add_axes([.44, 0, .235, .92]); c = fig.add_axes([.815, .20, .17, .66]); a.set(xlim=(0, 3.08), ylim=(0, 2.116)); a.axis("off"); [fig.text(x, .985, t, fontsize=8, va="top") for x, t in ((.008, "(a) What happened on the host"), (.45, "(b) What the metadata show"), (.685, "(c) What may be closed"))]
    N = {"winword.exe": (.33, 1.16, INK, -1), "powershell.exe": (1.02, 1.16, INK, 1), "net.exe": (1.72, 1.66, C["green"][0], 1), "rundll32.exe": (1.72, .66, C["red"][0], -1), "memory dump": (2.52, .66, C["red"][0], -1), "remote tool": (1.02, .42, INK, -1)}
    for u, v in (("winword.exe", "powershell.exe"), ("powershell.exe", "net.exe"), ("powershell.exe", "rundll32.exe"), ("rundll32.exe", "memory dump"), ("powershell.exe", "remote tool")): p, q = np.array(N[u][:2]), np.array(N[v][:2]); e = (q - p) / np.linalg.norm(q - p); arrow(a, p + .15 * e, q - .155 * e, N[v][2])
    for n, (x, y, col, up) in N.items(): a.add_patch(Circle((x, y), .13, fc="white", ec=col, lw=1.2, zorder=4)); a.text(x, y, ">_", ha="center", va="center", fontsize=7, color=col, zorder=5, family="DejaVu Sans Mono") if n != "memory dump" else [a.plot([x - .06, x + .06], [y + d] * 2, color=col, lw=1, zorder=5) for d in (-.045, 0, .045)]; a.text(x - (.14 if n == "powershell.exe" else 0), y + up * .17, n, ha="center", va="bottom" if up > 0 else "top", fontsize=7, color=col)
    for k, dy in enumerate((.25, .085, -.08, -.245), 1): a.text(2.36, 1.66 + dy, f"Q{k}: benign", fontsize=7, va="center", color=C["green"][0]); a.plot([2.33, 1.88], [1.66 + dy, 1.66 + .25 * dy], color=C["green"][0], lw=.8, ls=":")
    a.text(2.52, .29, "never asked about", fontsize=7, ha="center", color=C["red"][0], style="italic")
    b.set(xlim=(0, 1.683), ylim=(0, 2.116)); b.axis("off"); Q = {1: (.45, 1.58), 2: (1.25, 1.58), 3: (.45, .86), 4: (1.25, .86)}
    for i, j in ((1, 2), (1, 4), (2, 3), (2, 4), (3, 4)): b.plot(*zip(Q[i], Q[j]), color=C["violet"][0], lw=1, ls=(0, (3, 2)), zorder=1)
    b.plot(*zip(Q[1], Q[3]), color=INK, lw=2.2, zorder=1); b.text(.27, 1.22, "same event", fontsize=7, ha="right", va="center", rotation=90)
    for k, (x, y) in Q.items(): b.add_patch(Circle((x, y), .16, fc=C["green"][1], ec=C["green"][0], lw=1.1, zorder=3)); b.text(x, y, f"Q{k}", ha="center", va="center", fontsize=7.5, color=C["green"][0], fontweight="bold", zorder=4)
    b.plot([.06, .26], [.36, .36], color=INK, lw=2.2); b.text(.32, .36, "certain link", fontsize=7, va="center"); b.plot([.06, .26], [.17, .17], color=C["violet"][0], lw=1, ls=(0, (3, 2))); b.text(.32, .17, "possible link (windows overlap)", fontsize=7, va="center")
    c.barh([2, 1, 0], [v for _, v in val], color=[C["grey"][0], C["grey"][0], C["violet"][0]], height=.55); c.axvline(4, color=C["red"][0], lw=1, ls="--"); c.set(yticks=[2, 1, 0], yticklabels=[n for n, _ in val], xlabel="Attack probability (%)", xlim=(0, 9), ylim=(-.5, 2.75)); c.tick_params(axis="y", length=0); c.text(4.15, 2.72, "4%", fontsize=7, color=C["red"][0], va="top")
    for y, (_, v) in zip((2, 1, 0), val): c.text(v + .2, y, f"{v:.1f}", va="center", fontsize=7)
    print("worked example:", [(n.replace(chr(10), " "), round(float(v), 2)) for n, v in val]); return fig


LAB = {"M0": "Counts", "M0+budget": "Counts + budget", "COARSE": "All links", "COARSE+budget": "All links + budget", "RCC": "RCC", "RCC+": "RCC+", "RCC+budget": "RCC + budget", "AP-RDC": "AP-RDC", "oracle": "Oracle"}
def plane():
    s = pd.read_csv(M / "exp11_summary.csv").set_index("method"); fig, ax = plt.subplots(figsize=(3.5, 2.55)); ax.axhline(4, color=C["red"][0], lw=1, ls="--"); ax.text(56, 4.1, "4% limit", fontsize=7, color=C["red"][0], va="bottom"); off = {"M0": (0, -10), "M0+budget": (-4, 8), "COARSE": (7, 9), "COARSE+budget": (6, -3), "RCC": (-6, 6), "RCC+": (6, -6), "RCC+budget": (-8, 9), "AP-RDC": (0, -10), "oracle": (6, -3)}
    for k, n in LAB.items():
        r = s.loc[k]; col, mk = ("violet", "o") if k in ("RCC", "RCC+", "RCC+budget", "AP-RDC") else ("green", "*") if k == "oracle" else ("grey", "s" if "COARSE" in k else "D"); x, y, u = 100 * r.closure_mean, 100 * r.worst, 100 * r.worst_upper; ax.plot([x, x], [y, u], color=C[col][0], lw=1); ax.scatter(x, y, s=34 if k != "oracle" else 60, marker=mk, color=C[col][0], fc=C[col][0] if "budget" not in k else "white", zorder=3, lw=1.1); ax.annotate(n, (x, y), off[k], textcoords="offset points", fontsize=7, color=C[col][0], fontweight="bold" if k == "AP-RDC" else "normal", ha="right" if off[k][0] < 0 else "left" if off[k][0] else "center", va="center")
    ax.set(xlabel="Alerts closed, mean over 24 conditions (%)", ylabel="Attacks among closures,\nworst condition (%)", xlim=(11, 63), ylim=(0, 9.2)); fig.tight_layout(pad=.3); return fig


def agents():
    d = pd.read_csv(M / "exp17_summary.csv"); d = d[(d.arena == "simulated")]; W = ["playbook", "persistent", "avoider"]; fig, ax = plt.subplots(1, 2, figsize=(3.5, 2.35), gridspec_kw={"wspace": .42}); S_ = [("no certification", "none", "", "red", "D"), ("RCC+ as gate", "RCC+", "", "violet", "o"), ("RCC+ with feedback", "none", " with feedback", "green", "s")]
    for j, (lab, c, sfx, col, mk) in enumerate(S_):
        r = pd.concat([d[(d.investigator == w + sfx) & (d.certifier == c)] for w in W]); y = np.arange(3)[::-1] + .22 * (1 - j); ax[0].errorbar(100 * r.attack_share, y, xerr=100 * np.array([r.attack_share - r.share_low, r.share_high - r.attack_share]), fmt=mk, ms=4, color=C[col][0], elinewidth=1, label=lab); ax[1].plot(100 * r.closure_rate, y, mk, ms=4, color=C[col][0])
    ax[0].axvline(4, color=INK, lw=.8, ls="--"); ax[0].set(yticks=[2, 1, 0], yticklabels=["Playbook", "Persistent", "Avoider"], xlabel="Attacks among\nclosures (%)", xlim=(0, None)); ax[1].set(yticks=[2, 1, 0], yticklabels=[], xlabel="Alerts closed\n(%)", xlim=(0, None)); [a.tick_params(axis="y", length=0) for a in ax]; [a.set_ylim(-.5, 2.5) for a in ax]; fig.legend(*ax[0].get_legend_handles_labels(), loc="upper center", ncol=3, fontsize=7, handletextpad=.1, columnspacing=.8, bbox_to_anchor=(.5, 1.0)); fig.subplots_adjust(left=.19, right=.98, bottom=.22, top=.88); return fig


def region():
    c = pd.read_csv(M / "exp18_coverage.csv"); c = c[c.world == "copy"].groupby("campaigns").covered.agg(["sum", "size"]); t = pd.read_csv(M / "exp19_summary.csv"); from scipy.stats import beta; fig, ax = plt.subplots(1, 2, figsize=(3.5, 2.3), gridspec_kw={"wspace": .5}); x = c.index.to_numpy(); p = c["sum"] / c["size"]; lo, hi = beta.ppf(.025, c["sum"], c["size"] - c["sum"] + 1), np.where(c["sum"] == c["size"], 1, beta.ppf(.975, c["sum"] + 1, np.maximum(c["size"] - c["sum"], 1e-9)))
    ax[0].axhline(95, color=INK, lw=.8, ls="--"); ax[0].errorbar(x, 100 * p, yerr=100 * np.array([p - lo, hi - p]), fmt="o-", ms=3.5, lw=1.1, color=C["violet"][0]); g = t[t.method == "RCC+"]; ax[0].plot(g.campaigns, 100 * g.all_dominated, "s-", ms=3.5, lw=1.1, color=C["grey"][0]); ax[0].set(ylabel="Truth covered (% of\ntraining samples)", ylim=(0, 104))
    for m, n, col, mk in (("True parameters", "true parameters", "green", "*"), ("RCC+", "RCC+", "grey", "s"), ("REGION + budget", "region, budget", "violet", "o"), ("REGION", "region", "violet", "o")): g = t[t.method == m]; ax[1].plot(g.campaigns, 100 * g.closure_rate, mk + ("--" if "budget" in m else "-"), ms=5 if mk == "*" else 3.5, lw=1.1, color=C[col][0], mfc="white" if "budget" in m else C[col][0], label=n)
    ax[1].set(ylabel="Alerts closed (%)", ylim=(0, None)); [(a.set_xscale("log"), a.set_xticks([60, 120, 250, 500, 1000], ["60", "", "250", "", "1000"]), a.minorticks_off(), a.set_xlabel("Training campaigns")) for a in ax]; ax[0].text(.97, .82, "region", transform=ax[0].transAxes, ha="right", fontsize=7, color=C["violet"][0]); ax[0].text(.97, .08, "20 refits (RCC+)", transform=ax[0].transAxes, ha="right", fontsize=7, color=C["grey"][0]); fig.legend(*ax[1].get_legend_handles_labels(), loc="upper right", ncol=2, fontsize=7, columnspacing=.9, handlelength=1.6, bbox_to_anchor=(1., 1.02)); fig.subplots_adjust(left=.17, right=.985, bottom=.19, top=.82); [a.text(-.02, 1.05, l, transform=a.transAxes, fontsize=8, fontweight="bold", ha="right") for a, l in zip(ax, "ab")]; return fig


FIGS = {"ieee_region": region, "ieee_workflow": workflow, "ieee_uncertainty": uncertainty, "ieee_attack_graph": attack_graph, "ieee_plane": plane, "ieee_agents": agents}
def main(names=None):
    style()
    for n in names or FIGS: f = FIGS[n](); f.savefig(F / f"{n}.pdf"); f.savefig(F / f"{n}.png"); plt.close(f)
if __name__ == "__main__": main(sys.argv[1:])
