#!/usr/bin/env python3
"""Two figures from summary.json only."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
S = json.loads((ROOT / "results" / "summary.json").read_text())

# Fig 1: headline by stratum with FPC CI (census: no bar)
labels, vals, lo_err, hi_err = [], [], [], []
for s in ("S1", "S2", "S3", "S4"):
    blk = S["strata"][s]
    h = blk["headline"]
    labels.append(f"{s}\n{blk["ranks"][0]}-{blk["ranks"][1]}\n{h["k"]}/{h["n"]}")
    vals.append(h["pct"])
    if h["ci95"]:
        lo_err.append(h["pct"] - h["ci95"][0])
        hi_err.append(h["ci95"][1] - h["pct"])
    else:
        lo_err.append(0)
        hi_err.append(0)
fig, ax = plt.subplots(figsize=(6.2, 3.6))
ax.bar(labels, vals, color="#4C72B0", edgecolor="black", linewidth=0.6)
ax.errorbar(range(1,4), vals[1:], yerr=[lo_err[1:], hi_err[1:]], fmt="none",
            ecolor="black", capsize=4, linewidth=1.0)
for i, v in enumerate(vals):
    ax.text(i, v + hi_err[i] + 1.5, f"{v:.1f}%", ha="center", fontsize=9)
ax.axhline(S["headline_truly_unresolved"]["pct"], color="#C44E52",
           linestyle="--", linewidth=1.0,
           label=f"frame-weighted {S['headline_truly_unresolved']['pct']:.1f}%")
ax.set_ylabel("truly unresolved (% of code-bearing,\nnon-deprecated)")
ax.set_ylim(0, 100)
ax.legend(frameon=False, fontsize=9, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
for d in (ROOT / "figures", ROOT / "paper" / "figures"):
    d.mkdir(parents=True, exist_ok=True)
    fig.savefig(d / "fig1_strata.png", dpi=200)
plt.close(fig)

# Fig 2: frame-weighted composition
order = ["truly_unresolved", "declared_limited", "declared_true",
         "declared_false", "codeless", "deprecated", "fetch_error"]
names = {"truly_unresolved": "truly unresolved", "declared_limited": "declared limited",
         "declared_true": "declared true", "declared_false": "declared false",
         "codeless": "codeless", "deprecated": "deprecated", "fetch_error": "fetch error"}
colors = ["#C44E52", "#55A868", "#4C72B0", "#8172B2", "#CCB974", "#937860", "#8C8C8C"]
vals2 = [S["composition_frame_weighted"][c]["pct"] for c in order]
fig, ax = plt.subplots(figsize=(6.2, 3.4))
left = 0.0
for c, v, col in zip(order, vals2, colors):
    ax.barh([0], [v], left=left, color=col, edgecolor="white", linewidth=0.8,
            label=f"{names[c]} {v:.1f}%")
    if v >= 4:
        ax.text(left + v / 2, 0, f"{v:.1f}%", ha="center", va="center",
                fontsize=9, color="white")
    left += v
ax.set_xlim(0, 100)
ax.set_yticks([])
ax.set_xlabel("frame-weighted share of top-15,000 Open VSX extensions (%)")
ax.legend(frameon=False, fontsize=8.5, loc="upper center",
          bbox_to_anchor=(0.5, -0.32), ncol=4)
ax.spines[["top", "right", "left"]].set_visible(False)
fig.tight_layout()
for d in (ROOT / "figures", ROOT / "paper" / "figures"):
    fig.savefig(d / "fig2_composition.png", dpi=200, bbox_inches="tight")
plt.close(fig)
print("figures done", vals, vals2)
