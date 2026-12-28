"""Regenerate supplementary Figures 12–14 from the submitted experiment archives.

Run from the repository root:
    python experiments/plot_submitted_evidence.py
The script reads only results/submitted_outputs and writes PNG/PDF assets to results/figures.
"""
from pathlib import Path
import gzip
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "figures"
RAW = ROOT / "results" / "submitted_outputs"
OUT.mkdir(parents=True, exist_ok=True)

def csv(path):
    return pd.read_csv(path, compression="gzip" if str(path).endswith(".gz") else None)

# Figure 12 — Exp4 scenario/model summary.
exp4 = csv(RAW / "Exp4_real_alerts" / "exp4_summary.csv")
models = [m for m in ["M0", "M1", "M2", "M4"] if m in set(exp4["model"])]
agg = exp4.groupby("model")[["brier", "auroc"]].mean().reindex(models)
fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
agg["brier"].plot(kind="bar", ax=axes[0], rot=0, title="Mean Brier score (lower is better)", color="#3b82a0")
agg["auroc"].plot(kind="bar", ax=axes[1], rot=0, title="Mean AUROC (higher is better)", color="#4b8f72")
for ax in axes:
    ax.set_xlabel("Model")
    ax.grid(axis="y", alpha=.25)
    ax.set_axisbelow(True)
fig.suptitle(f"Experiment 4 — submitted real-alert summary (n={len(exp4)} scenario/model rows)", fontweight="bold")
fig.tight_layout()
fig.savefig(OUT / "fig12_exp4_real_alert_summary.png", dpi=220, bbox_inches="tight")
fig.savefig(OUT / "fig12_exp4_real_alert_summary.pdf", bbox_inches="tight")
plt.close(fig)

# Figure 13 — Exp8 submitted artifact inventory, not a performance claim.
e8 = RAW / "Exp8_Exp17llm" / "TriageAssure_Original_Cleaned" / "Exp8"
steps, fixed, free, random = [csv(e8 / f) for f in ["exp8_steps.csv", "exp8_fixed.csv.gz", "exp8_free.csv", "exp8_random.csv"]]
counts = [len(steps), len(fixed), len(free), len(random)]
fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
axes[0].bar(["steps", "fixed", "free", "random"], counts, color="#3b82a0")
axes[0].set(title="Submitted Exp8 rows by artifact", ylabel="Rows")
if "action" in fixed.columns:
    vc = fixed["action"].value_counts()
    axes[1].bar(vc.index.astype(str), vc.values, color="#4b8f72")
    axes[1].set_title("Recorded actions in fixed-output CSV")
else:
    axes[1].bar(["no_new", "new"], [(steps["no_new"] == True).sum(), (steps["no_new"] == False).sum()], color="#4b8f72")
    axes[1].set_title("Repeat observation flags in step file")
for ax in axes:
    ax.grid(axis="y", alpha=.25)
    ax.set_axisbelow(True)
    ax.set_ylabel("Rows")
fig.suptitle(f"Experiment 8 — submitted artifact inventory (n={sum(counts)} rows)", fontweight="bold")
fig.text(.5, .01, "Descriptive inventory only; not a performance or generalisation estimate.", ha="center", fontsize=8)
fig.tight_layout(rect=[0, .05, 1, .93])
fig.savefig(OUT / "fig13_exp8_artifact_inventory.png", dpi=220, bbox_inches="tight")
fig.savefig(OUT / "fig13_exp8_artifact_inventory.pdf", bbox_inches="tight")
plt.close(fig)

# Figure 14 — Exp17llm submitted record inventory, not a performance claim.
e17 = RAW / "Exp8_Exp17llm" / "TriageAssure_Original_Cleaned" / "Exp17llm"
llm = csv(e17 / "exp17_llm.csv.gz")
fig, axes = plt.subplots(1, 2, figsize=(9, 4.2))
status = llm["status"].fillna("(blank)").value_counts()
axes[0].bar(status.index.astype(str), status.values, color="#3b82a0")
axes[0].set(title="Recorded run statuses", ylabel="Rows")
closed = pd.to_numeric(llm["closed"], errors="coerce").fillna(0).astype(int)
axes[1].bar(["not closed", "closed"], [(closed == 0).sum(), (closed == 1).sum()], color="#4b8f72")
axes[1].set(title="Recorded closure field", ylabel="Rows")
for ax in axes:
    ax.grid(axis="y", alpha=.25)
    ax.set_axisbelow(True)
fig.suptitle(f"Experiment 17llm — submitted record summary (n={len(llm)} rows)", fontweight="bold")
fig.text(.5, .01, "Descriptive summary of the supplied compressed CSV; small sample, not a population-level claim.", ha="center", fontsize=8)
fig.tight_layout(rect=[0, .05, 1, .93])
fig.savefig(OUT / "fig14_exp17llm_record_summary.png", dpi=220, bbox_inches="tight")
fig.savefig(OUT / "fig14_exp17llm_record_summary.pdf", bbox_inches="tight")
plt.close(fig)

print("Generated Figures 12–14 from submitted archive outputs.")
