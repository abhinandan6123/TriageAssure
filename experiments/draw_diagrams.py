"""Block diagrams of the manuscript. Numbers in the worked example are computed by the library, not typed."""
import pathlib, sys
import numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import to_rgb
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src")); FIG = ROOT / "results/figures"
NAVY, TEAL, ORANGE, GREEN, RED, SLATE, PURPLE = "#1B4B8A", "#0B6E78", "#B4500B", "#1E7A3C", "#A82A2A", "#475569", "#5B3E96"; INK = "#1E293B"
mix = lambda c, t, k: tuple(np.array(to_rgb(c)) * (1 - k) + np.array(to_rgb(t)) * k)


def style():
    have = {f.name for f in font_manager.fontManager.ttflist}; plt.rcParams.update({"font.family": "Inter" if "Inter" in have else "DejaVu Sans", "mathtext.fontset": "stixsans", "font.size": 7.2, "text.color": INK, "savefig.dpi": 600, "pdf.fonttype": 42})


def canvas(w, h):
    fig = plt.figure(figsize=(w, h)); ax = fig.add_axes([0, 0, 1, 1]); ax.set(xlim=(0, w), ylim=(0, h)); ax.axis("off"); return fig, ax


def grad(ax, x, y, w, h, stops, clip, z):
    """Vertical gradient; stops = [(position from the bottom, colour), ...]."""
    p = np.linspace(0, 1, 256); s = np.array([a for a, _ in stops]); c = np.array([to_rgb(b) for _, b in stops]); im = np.stack([np.interp(p, s, c[:, k]) for k in range(3)], 1)[:, None]
    a = ax.imshow(np.repeat(im, 2, 1), extent=(x, x + w, y, y + h), origin="lower", aspect="auto", zorder=z, interpolation="bilinear"); a.set_clip_path(clip)


def rbox(x, y, w, h, r, **k): return FancyBboxPatch((x + r, y + r), w - 2 * r, h - 2 * r, boxstyle=f"round,pad={r},rounding_size={r}", **k)


def shadow(ax, x, y, w, h, r, z):
    for i in range(7): g = .008 * i; ax.add_patch(rbox(x + .018 - g, y - .032 - g, w + 2 * g, h + 2 * g, r + g, fc="#0F172A", ec="none", alpha=.034, zorder=z))


def glossy(ax, x, y, w, h, color, z=3, r=.06):
    """Saturated glossy surface: dark base, lighter crown and a soft highlight on its upper half."""
    shadow(ax, x, y, w, h, r, z - .5); b = ax.add_patch(rbox(x, y, w, h, r, fc=color, ec=mix(color, "black", .25), lw=.6, zorder=z)); grad(ax, x, y, w, h, [(0, mix(color, "black", .16)), (.5, color), (.52, mix(color, "white", .10)), (1, mix(color, "white", .20))], b, z + .1)


def card(ax, x, y, w, h, color, title, lines=(), head=.215, fs=7.2, z=3, tag=None):
    """Glass card: glossy header with a white title and a tinted body."""
    r = .06; shadow(ax, x, y, w, h, r, z - .5); b = ax.add_patch(rbox(x, y, w, h, r, fc="white", ec=color, lw=.8, zorder=z)); grad(ax, x, y, w, h - head, [(0, mix(color, "white", .80)), (.75, mix(color, "white", .95)), (1, "white")], b, z + .1)
    grad(ax, x, y + h - head, w, head, [(0, mix(color, "black", .16)), (.5, color), (.52, mix(color, "white", .10)), (1, mix(color, "white", .20))], b, z + .2); ax.add_patch(rbox(x, y, w, h, r, fc="none", ec=mix(color, "black", .2), lw=.8, zorder=z + .3))
    ax.text(x + .08, y + h - head / 2 - .005, title, color="white", weight="semibold", fontsize=fs + .3, va="center", zorder=z + 1)
    if tag: ax.text(x + w - .07, y + h - head / 2 - .005, tag, color="white", fontsize=fs - .2, va="center", ha="right", zorder=z + 1)
    n = len(lines); H = h - head; d = min(H / max(n, 1), .19)
    for i, t in enumerate(lines): ax.text(x + .08, y + H / 2 + ((n - 1) / 2 - i) * d - .002, t, fontsize=fs + (1.1 if t.startswith("$") and t.rstrip(",  exact").endswith("$") else 0), va="center", zorder=z + 1)


def panel(ax, x, y, w, h, color, label):
    b = ax.add_patch(rbox(x, y, w, h, .09, fc="white", ec=mix(color, "white", .45), lw=.7, zorder=1)); grad(ax, x, y, w, h, [(0, mix(color, "white", .88)), (1, mix(color, "white", .96))], b, 1.1); ax.text(x + .1, y + h - .12, label, weight="bold", fontsize=8, color=mix(color, "black", .15), va="center", zorder=2)


def arrow(ax, pts, color=SLATE, lw=1.5, label=None, lp=None, ha="center"):
    """Polyline arrow with a pale casing, so that crossings stay readable."""
    P = np.array(pts, float); ax.plot(*P[:-1].T, color="white", lw=lw + 1.8, zorder=2.4, solid_joinstyle="round") if len(P) > 2 else None
    if len(P) > 2: ax.plot(*P[:-1].T, color=color, lw=lw, zorder=2.5, solid_joinstyle="round", solid_capstyle="butt")
    ax.add_patch(FancyArrowPatch(P[-2], P[-1], arrowstyle="-|>,head_length=3.6,head_width=2.1", lw=lw, color=color, shrinkA=0, shrinkB=0, zorder=2.6, mutation_scale=1, joinstyle="miter"))
    if label: ax.text(*lp, label, fontsize=7, color=mix(color, "black", .15), ha=ha, va="center", zorder=6)


def framework():
    fig, ax = canvas(6.4, 4.55)
    # learning lane
    panel(ax, .22, 3.44, 6.12, 1.06, PURPLE, "Learn offline")
    card(ax, .34, 3.53, 1.62, .72, PURPLE, "Labelled campaigns", ["training / calibration", "no campaign in both"]); card(ax, 2.30, 3.53, 2.20, .72, PURPLE, "Penalised likelihood", [r"$\hat\pi,\ \theta_0,\ \theta_1,\ \kappa,\ r(o\,|\,z)$", r"$\kappa$ from certain links only"]); card(ax, 4.84, 3.53, 1.40, .72, PURPLE, "Parameter set", [r"$\Psi$: refits per sample", "and organisation"])
    arrow(ax, [(1.98, 3.85), (2.29, 3.85)], PURPLE); arrow(ax, [(4.52, 3.85), (4.83, 3.85)], PURPLE)
    # investigate
    panel(ax, .22, .30, 1.86, 3.02, NAVY, "1  Investigate")
    card(ax, .34, 2.32, 1.62, .72, NAVY, "Investigator", ["analyst or AI agent;", r"chooses query $u_t$"]); card(ax, .34, 1.42, 1.62, .60, NAVY, "Telemetry", ["SIEM, EDR, IDS records"]); card(ax, .34, .40, 1.62, .74, NAVY, "Evidence ledger", [r"outcome $o_i$, event ids $S_i$,", r"host $c_i$, window $W_i$"])
    arrow(ax, [(1.15, 2.31), (1.15, 2.03)], NAVY); arrow(ax, [(1.15, 1.41), (1.15, 1.15)], NAVY)
    # bracket
    panel(ax, 2.20, .30, 2.42, 3.02, TEAL, "2  Bound over groupings")
    card(ax, 2.30, .40, 1.06, .88, TEAL, r"Lower graph", [r"$G_L$: certain links", "same event id"], fs=7); card(ax, 3.46, .40, 1.06, .88, TEAL, r"Upper graph", [r"$G_U$: any link not", "excluded by time"], fs=7)
    card(ax, 2.30, 1.55, 2.22, .60, TEAL, "Component evidence", [r"$\varphi(C)=\log\,P(o_C\,|\,1)\,/\,P(o_C\,|\,0)$"]); card(ax, 2.30, 2.42, 2.22, .62, TEAL, "Least favourable grouping", [r"$\max_{H\in\mathcal{H}}\ \sum_{C\in H}\varphi(C)$,  exact"])
    arrow(ax, [(1.98, .77), (2.29, .77)], NAVY); arrow(ax, [(2.83, 1.29), (2.83, 1.54)], TEAL); arrow(ax, [(3.99, 1.29), (3.99, 1.54)], TEAL); arrow(ax, [(3.41, 2.16), (3.41, 2.41)], TEAL); arrow(ax, [(4.30, 3.52), (4.30, 3.05)], PURPLE)
    # decide
    panel(ax, 4.74, .30, 1.60, 3.02, ORANGE, "3  Decide"); card(ax, 4.84, 2.22, 1.40, .82, ORANGE, "Risk bound", [r"$\bar q$, or $\max_{\psi\in\Psi}\bar q_\psi$", r"compare with $\tau$"]); arrow(ax, [(4.53, 2.73), (4.83, 2.73)], TEAL); arrow(ax, [(5.54, 3.52), (5.54, 3.05)], PURPLE)
    for y, c, t, s in ((1.60, GREEN, "Close", r"$\bar q\leq\tau$, benign result"), (.99, RED, "Escalate", "queries exhausted"), (.40, SLATE, "Ask again", "otherwise")): glossy(ax, 4.98, y, 1.26, .42, c); ax.text(5.61, y + .285, t, color="white", weight="semibold", fontsize=7.8, ha="center", va="center", zorder=6); ax.text(5.61, y + .125, s, color="white", fontsize=7, ha="center", va="center", zorder=6)
    ax.plot([4.86, 4.86], [2.21, .61], color=ORANGE, lw=1.5, zorder=2.5)
    for y in (1.81, 1.20, .61): arrow(ax, [(4.872, y), (4.97, y)], ORANGE)
    arrow(ax, [(5.61, .39), (5.61, .13), (.10, .13), (.10, 2.62), (.33, 2.62)], SLATE, label="next query", lp=(3.4, .205)); return fig


def worked_example():
    from triage_assure import risk_model as R, simulator as S; from triage_assure.robust import BlockSolver
    s = BlockSolver(R.oracle_model(S.SimConfig(rho=.75))); lg = lambda p: np.log(p / (1 - p)); post = lambda groups: 1 / (1 + np.exp(-(lg(S.PRIOR) + sum(float(s.phi((0, len(g), 0))) for g in groups)))); ones = lambda n: post([(i,) for i in range(n)])
    H = [[(1, 2), (3,), (4,)], [(1, 2), (3, 4)], [(1, 2, 3), (4,)], [(1, 2, 4), (3,)], [(1, 2, 3, 4)]]; q = [post(h) for h in H]; assert np.isclose(max(q), 1 / (1 + np.exp(-(lg(S.PRIOR) + s.worst([(0, 2, 0), (0, 1, 0), (0, 1, 0)])))))
    fig, ax = canvas(6.4, 2.95); C = {1: NAVY, 2: NAVY, 3: TEAL, 4: PURPLE}
    def node(x, y, i, r=.115): ax.add_patch(Circle((x + .008, y - .018), r + .012, fc="#0F172A", alpha=.16, ec="none", zorder=4)); b = ax.add_patch(Circle((x, y), r, fc=C[i], ec=mix(C[i], "black", .25), lw=.6, zorder=5)); grad(ax, x - r, y - r, 2 * r, 2 * r, [(0, mix(C[i], "black", .15)), (.5, C[i]), (.55, mix(C[i], "white", .10)), (1, mix(C[i], "white", .22))], b, 5.1); ax.text(x, y - .004, str(i), color="white", weight="bold", fontsize=7.6, ha="center", va="center", zorder=6)
    panel(ax, .05, .06, 1.92, 2.83, NAVY, "a  Four benign answers"); W = {1: (0, 24), 2: (7, 31), 3: (27, 49), 4: (44, 64)}
    for k, (i, (u, v)) in enumerate(W.items()):
        y = 2.32 - .46 * k; node(.24, y, i); x0, x1 = .46 + u * .0218, .46 + v * .0218; b = ax.add_patch(rbox(x0, y - .075, x1 - x0, .15, .05, fc=C[i], ec=mix(C[i], "black", .2), lw=.6, zorder=4)); grad(ax, x0, y - .075, x1 - x0, .15, [(0, mix(C[i], "white", .55)), (.5, mix(C[i], "white", .68)), (1, mix(C[i], "white", .9))], b, 4.1); ax.text((x0 + x1) / 2, y, "event 17" if i < 3 else "no id", fontsize=7, ha="center", va="center", zorder=5)
    arrow(ax, [(.44, .52), (1.88, .52)], SLATE, .9); ax.text(1.16, .36, "query window in time", fontsize=7, ha="center", va="center"); ax.text(1.0, .19, "Which describe the same event?", fontsize=7, ha="center", va="center", style="italic", zorder=5)
    panel(ax, 2.10, .06, 1.56, 2.83, TEAL, "b  Bracket")
    for y, t, L, st in ((1.98, r"$G_L$: certain", [(1, 2)], "-"), (.72, r"$G_U$: not excluded", [(1, 2), (2, 3), (3, 4)], "--")):
        X = {i: 2.38 + .333 * (i - 1) for i in C}; b = [(1, 2), (3,), (4,)] if st == "-" else [(1, 2, 3, 4)]; ax.text(2.88, y + .42, t, fontsize=7.2, ha="center", va="center", zorder=5)
        for g in b: ax.add_patch(rbox(X[g[0]] - .155, y - .175, X[g[-1]] - X[g[0]] + .31, .35, .14, fc=mix(TEAL, "white", .72), ec=TEAL, lw=.8, ls=st, zorder=3))
        for i, j in L: ax.plot([X[i], X[j]], [y, y], color=INK, lw=1.4, ls="-" if (i, j) == (1, 2) else (0, (2, 1.5)), zorder=3.5)
        [node(X[i], y, i) for i in C]
    ax.text(2.88, 1.60, "event ids agree", fontsize=7, ha="center", va="center", zorder=5); ax.text(2.88, .37, "windows touch", fontsize=7, ha="center", va="center", zorder=5)
    panel(ax, 3.79, .06, 2.56, 2.83, ORANGE, "c  Attack probability by grouping"); x0, sc = 4.86, 14.0; ys = np.linspace(2.36, .60, 6); rows = [("counts only", ones(4), SLATE)] + [(h, v, GREEN if v <= .04 else RED) for h, v in zip(H, q)]
    for y, (h, v, c) in zip(ys, rows):
        if h == "counts only": ax.text(3.92, y, "Counts only", fontsize=7.2, va="center", zorder=5)
        else:
            x = 3.92
            for g in h: w = .165 * len(g) + .02; ax.add_patch(rbox(x, y - .09, w, .18, .05, fc=mix(ORANGE, "white", .78), ec=mix(ORANGE, "white", .2), lw=.7, zorder=4)); [ax.text(x + .0925 + .165 * k, y - .003, str(i), fontsize=7, ha="center", va="center", zorder=5) for k, i in enumerate(g)]; x += w + .035
        glossy(ax, x0, y - .08, max(v * sc, .1), .16, c, r=.03); ax.text(6.27, y, f"{100 * v:.1f}%", fontsize=7.2, weight="semibold" if v == max(q) else "normal", va="center", ha="right", zorder=5)
    xt = x0 + .04 * sc; ax.plot([xt, xt], [.44, 2.52], color=INK, lw=1, ls=(0, (3, 2)), zorder=2.9); ax.text(xt, .34, r"closure threshold $\tau$ = 4%", fontsize=7, ha="center", va="center", zorder=5); ax.text(5.07, .17, "RCC uses the last row: do not close", fontsize=7.2, weight="semibold", color=RED, ha="center", va="center", zorder=5)
    arrow(ax, [(1.98, 1.5), (2.09, 1.5)], NAVY); arrow(ax, [(3.67, 1.5), (3.78, 1.5)], TEAL); print("worked example (%):", [round(100 * v, 2) for v in q], "counts", round(100 * ones(4), 2)); return fig


def protocol():
    fig, ax = canvas(6.4, 3.45); ys = [2.62, 2.02, 1.42, .82, .22]; h = .50
    for x, t in ((.80, "Evidence source"), (2.32, "Fit and freeze"), (4.02, "Stress test"), (5.60, "Endpoint")): ax.text(x, 3.30, t, fontsize=8, weight="bold", ha="center", va="center")
    card(ax, .06, 1.62, 1.48, 1.42, NAVY, "Simulator", ["known true grouping", "copying generator", "Gaussian copula", r"$\rho$ sets the dependence"], fs=7); card(ax, .06, .22, 1.48, 1.12, NAVY, "Real alerts", ["AIT-ADS, APT29,", "DEDALE, SOCBED", "labels per alert"], fs=7)
    card(ax, 1.74, 1.98, 1.16, 1.06, PURPLE, "Fit", ["training campaigns", "or other real", "environments"], fs=7); card(ax, 1.74, .80, 1.16, .90, PURPLE, "Calibrate", ["baselines only;", "separate campaigns"], fs=7); glossy(ax, 1.74, .22, 1.16, .32, PURPLE); ax.text(2.32, .375, "Freeze models", color="white", weight="semibold", fontsize=7.5, ha="center", va="center", zorder=6)
    arrow(ax, [(1.55, 2.5), (1.73, 2.5)], NAVY); arrow(ax, [(1.55, .92), (1.64, .92), (1.64, 2.25), (1.73, 2.25)], NAVY); arrow(ax, [(2.32, 1.97), (2.32, 1.71)], PURPLE); arrow(ax, [(2.32, .79), (2.32, .55)], PURPLE)
    T = [("Redundancy shift", "24 conditions, 60 replicates", "Attack share of closures", "7.1"), ("Adaptive agents", "persistent; evidence masking", "Attack share, closures", "7.2"), ("Degraded metadata", "12 settings, 20 replicates", "Attack share, closures", "7.3"), ("Repeats on real alerts", "8 repeats, no new event", "Change in log-odds", "7.4"), ("Model and scheduler", "6 dependence levels, 4 budgets", "Brier score, query cost", "7.5, 7.6")]
    ax.plot([3.0, 3.0], [ys[-1] + h / 2, ys[0] + h / 2], color=PURPLE, lw=1.5, zorder=2.5); ax.plot([2.91, 3.0], [.38, .38], color=PURPLE, lw=1.5, zorder=2.5); ax.plot([3.0, 3.0], [.38, .47], color=PURPLE, lw=1.5, zorder=2.5)
    for y, (a, b, e, s) in zip(ys, T): card(ax, 3.12, y, 1.80, h, TEAL, a, [b], fs=7); card(ax, 5.10, y, 1.24, h, ORANGE, f"Section {s}", [e.replace("Attack share of closures", "Attacks in closures").replace("Attack share, closures", "Attacks in closures")], fs=7); arrow(ax, [(3.012, y + h / 2), (3.11, y + h / 2)], PURPLE); arrow(ax, [(4.93, y + h / 2), (5.09, y + h / 2)], TEAL)
    return fig


DIAGRAMS = {"diagram_framework": framework, "diagram_worked_example": worked_example, "diagram_protocol": protocol}
if __name__ == "__main__":
    style(); FIG.mkdir(exist_ok=True)
    for k, f in DIAGRAMS.items(): fig = f(); [fig.savefig(FIG / f"{k}.{e}", facecolor="white") for e in ("png", "pdf")]; plt.close(fig); print(k)
