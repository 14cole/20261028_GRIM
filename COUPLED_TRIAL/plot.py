"""Draw the memory screen from archived geometric counts."""
import json
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

from trial import HERE, screen

rows = sorted((r for r in json.loads((HERE/"plans.json").read_text()) if r["GHz"] == 10),
              key=screen)
fig, ax = plt.subplots(figsize=(9, 3.7))
ink, light, dark = "#1c3144", "#aed2dc", "#11647a"
fig.subplots_adjust(left=.16, right=.97, bottom=.16, top=.78)
for i, r in enumerate(rows):
    full, fins = screen(r)/1e9, screen(r, True)/1e9
    ax.barh(i, full, height=.58, color=light)
    ax.barh(i, fins, height=.58, color=dark)
    ax.text(full+1.4, i, f"{full:.1f}", va="center", color=ink, fontsize=10)
ax.set_yticks(range(5), ["Seven fins" if r["body"] == "seven" else "cad_"+r["body"]
                         for r in rows])
ax.set(xlim=(0, 118), ylim=(4.6, -.75))
ax.axvline(24, color="#c34025", lw=2)
ax.text(24, -.70, "24 GB", color="#a32711", weight="bold", ha="center", va="bottom")
ax.set_axisbelow(True)
ax.grid(axis="x", color="#e4e9ed")
ax.spines[:].set_visible(False)
ax.tick_params(length=0, colors=ink, pad=6)
fig.text(.035, .921, "Memory for the near coupling tables at 10 GHz", color=ink,
         weight="bold", fontsize=15)
fig.text(.035, .851, "Outboard triangles only", color=dark, fontsize=10, weight="bold")
fig.text(.34, .851, "+  Remaining belt and root triangles", color="#466d79", fontsize=10)
fig.text(.97, .028, "Decimal GB", ha="right", color=ink, fontsize=9)
fig.savefig(HERE/"memory.png", dpi=150)
