"""picture.py CHECKOUT MESH.exo OUT.png: the mesh of the test vehicle, its blocks, and a fin up close."""
import pathlib
import sys

import numpy as np

sys.path[:0] = [str(pathlib.Path(sys.argv[1]).resolve())]
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

from GRIM_Backend.geometry.surface import read_surface_blocks  # noqa: E402

COLORS = {"nose": "#257de0", "body": "#9aa7b4", "canards": "#f47230", "fins": "#00b894", "base": "#8e6bd6"}
INK, SOFT = "#1f2933", "#5b6770"


def view(azimuth, elevation):
    """Across the page, up the page, and toward the viewer."""
    a, e = np.radians([azimuth, elevation])
    toward = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    across = np.array([-np.sin(a), np.cos(a), 0.0])
    return np.stack([across, np.cross(toward, across), toward])


def draw(ax, triangles, block, names, frame, line):
    flat = triangles @ frame.T
    normal = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    lit = normal @ frame[2]
    some = np.flatnonzero(lit > 0)
    some = some[np.argsort(flat[some, :, 2].mean(1))]
    light = 0.55 + 0.45 * np.clip(normal[some] @ (frame.T @ (-0.3, 0.55, 0.78)), 0, 1)
    color = np.array([matplotlib.colors.to_rgb(COLORS[names[k]]) for k in block[some]]) * light[:, None]
    ax.add_collection(PolyCollection(flat[some][..., :2], facecolors=color, edgecolors=(0.1, 0.13, 0.16, 0.75), linewidths=line))
    ax.set_aspect("equal")
    ax.axis("off")


def main():
    triangles, block, names = read_surface_blocks(sys.argv[2])
    fig = plt.figure(figsize=(11, 7.2), facecolor="white")
    whole, near, tip = (fig.add_axes(box) for box in ((0.02, 0.50, 0.96, 0.40), (0.02, 0.05, 0.56, 0.43), (0.60, 0.05, 0.38, 0.43)))
    frame = view(-28.0, 24.0)
    draw(whole, triangles, block, names, frame, 0.12)
    flat = triangles.reshape(-1, 3) @ frame.T
    whole.set_xlim(flat[:, 0].min() - 1, flat[:, 0].max() + 1)
    whole.set_ylim(flat[:, 1].min() - 0.5, flat[:, 1].max() + 0.5)
    for ax, center, width, high, line in ((near, (0.0, 69.0, 3.0), 13.5, 7.2, 0.35), (tip, (6.95, 66.9, 0.0), 2.1, 1.65, 0.6)):
        look = frame if ax is near else view(35.0, 25.0)
        draw(ax, triangles, block, names, look, line)
        x, y, _ = look @ np.array(center)
        ax.set_xlim(x - width / 2, x + width / 2)
        ax.set_ylim(y - high / 2, y + high / 2)
        ax.add_patch(Rectangle((x - width / 2, y - high / 2), width, high, fill=False, edgecolor=SOFT, linewidth=1.0))
        ax.set_title("Canards" if ax is near else "Tip of a canard", fontsize=10.5, color=INK, loc="left", pad=4)
    fig.text(0.02, 0.955, f"Test vehicle for SENTRi: 84 in long, 6 in across, {len(triangles):,} triangles in five blocks",
             fontsize=13, color=INK, weight="semibold")
    fig.legend(handles=[Patch(color=COLORS[name], label=f"{k + 1}  {name}") for k, name in enumerate(names)], loc="upper left",
               bbox_to_anchor=(0.012, 0.945), ncols=5, frameon=False, fontsize=10, labelcolor=INK, handlelength=1.1)
    fig.savefig(sys.argv[3], dpi=170)


if __name__ == "__main__":
    main()
