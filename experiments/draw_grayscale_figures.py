"""Grayscale figures in Latin Modern type for the LaTeX PDF. Same data and drawing code as the colour figures; only colour and type change."""
import os, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; OUT = ROOT / "results/figures_gray"; os.environ["TA_FIGURES"] = str(OUT); OUT.mkdir(exist_ok=True); sys.path.insert(0, str(ROOT / "experiments"))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.collections import Collection
from matplotlib.colors import to_hex, to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.text import Text
import plot_figures as P, draw_diagrams as D
for f in ("regular", "bold", "italic"):
    for d in ("/usr/share/texmf/fonts/opentype/public/lm", "/usr/share/texlive/texmf-dist/fonts/opentype/public/lm"):
        if (q := pathlib.Path(d) / f"lmroman10-{f}.otf").exists(): fm.fontManager.addfont(str(q)); break
TYPE = {"font.family": ["Latin Modern Roman", "STIXGeneral"], "mathtext.fontset": "cm", "axes.unicode_minus": False, "pdf.fonttype": 3}; SIZE = {"axes.labelsize": 10, "axes.titlesize": 10, "xtick.labelsize": 8.3, "ytick.labelsize": 8.3, "legend.fontsize": 8.6}
SHADE = {"#c44e00": 0., "#8c2d04": .30, "#0072b2": .38, "#009e73": .45, "#7b4ea3": .52, "#e69f00": .56, "#7a7a7a": .48, "#9a9a9a": .56}   # focal method black; all others at least 3:1 on white
OPEN = {to_hex(P.NEW["oracle"][0])}                                     # the simulation reference has open markers
def gray(c):
    if isinstance(c, str) and c == "none": return c
    h = to_hex(c); r, g, b = to_rgb(c); v = SHADE.get(h, .299 * r + .587 * g + .114 * b); return (min(v, .58),) * 3 if h not in ("#ffffff",) and max(r, g, b) - min(r, g, b) < .02 and .58 < v < .8 else (v,) * 3
def text(s): return s.replace("×10⁻³", r"$\times 10^{-3}$").replace("ρ", r"$\rho$").replace("≥", r"$\geq$").replace("−", r"$-$")
def recolour(fig, focal_line=True):
    for a in fig.findobj():
        if isinstance(a, Text): a.set_text(text(a.get_text())); a.set_color(gray(a.get_color()))
        elif isinstance(a, Line2D):
            focal = to_hex(a.get_color()) == "#c44e00"; mf, me = a.get_markerfacecolor(), a.get_markeredgecolor(); a.set_color(gray(a.get_color())); a.set_markerfacecolor(gray(mf)); a.set_markeredgecolor(gray(me))
            if a.get_marker() == "h": a.set_marker("v")                          # without colour, a hexagon looks like a circle
            if to_hex(mf) in OPEN: a.set_markerfacecolor("white")
            if focal and focal_line and a.get_linestyle() != "None": a.set_linewidth(1.9)
        elif isinstance(a, Collection): a.set_edgecolor([gray(c[:3]) for c in a.get_edgecolor()])
    return fig
if __name__ == "__main__":
    P.style(); plt.rcParams.update(TYPE); plt.rcParams.update(SIZE)
    for k, f in {"fig6_concept": P.concept, "fig9_redundancy_levels": P.redundancy, "fig10_agent_metadata": P.agent_metadata, "fig11_real_repeats": P.real_repeats}.items(): fig = recolour(f(), k != "fig11_real_repeats"); k == "fig11_real_repeats" and fig.axes[0].set_xticks(range(2, 13, 2)); fig.savefig(OUT / f"{k}.pdf"); fig.savefig(OUT / f"{k}.png"); plt.close(fig)
    plt.rcdefaults(); D.style(); plt.rcParams.update(TYPE); plt.rcParams.update({"font.size": 7.6}); D.INK = "#1A1A1A"; plt.rcParams["text.color"] = D.INK
    D.NAVY, D.TEAL, D.ORANGE, D.GREEN, D.RED, D.SLATE, D.PURPLE = ("#%02x%02x%02x" % (v, v, v) for v in (62, 92, 40, 120, 20, 105, 78))
    for k, f in D.DIAGRAMS.items(): fig = f(); [a.set_text(text(a.get_text())) for a in fig.findobj(Text)]; fig.savefig(OUT / f"{k}.pdf", facecolor="white"); fig.savefig(OUT / f"{k}.png", facecolor="white", dpi=300); plt.close(fig)
