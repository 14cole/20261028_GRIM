"""true_distance.py CHECKOUT FOLDER [NAME_ROW_METHOD…]: is the tab's distance from the round skin the true one?

For the meshes of other_meshers.py the true shape is known: the round body is turned from the outline of
PO_full_wave_trial/cad.py. For every triangle with its three corners on it: how far its plane really lies below the
skin, at the worst of 66 points, against the distance that MeshShape keeps for the tab (``_below_round`` or
``_off_round``). Then the frequency at which 1/100 wavelength is reached on all but 1, 2, 3 and 5% of the round skin, by
the true distance and by the tab's.
"""
import pathlib
import sys

import numpy as np

tree = pathlib.Path(sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / "tools/GHOST")]
IN, C0 = 0.0254, 299792458.0
SHARES = (0.01, 0.02, 0.03, 0.05)


# radius, kind and length of the nose, its tip, and the boat tail (height, radius at the flat rear) of cad.py, inches
BODIES = {"codex": (4.0, "ogive", 24.0, 96.0, (10.0, 8 / 3)), "canards": (3.0, "ellipse", 3.0, 84.0, None),
          "cruise": (4.0, "ellipse", 9.0, 96.0, (10.0, 2.8)), "cruciform": (3.5, "ogive", 20.0, 100.0, None)}


def below(name, p):
    """How far points lie below the true round skin, in inches, by the exact shape of each stretch."""
    wide, kind, long, tip, tail = BODIES[name]
    r, z = np.hypot(p[..., 0], p[..., 1]), p[..., 2]
    start = tip - long
    found = wide - r
    if kind == "ogive":
        arc = (wide ** 2 + long ** 2) / (2 * wide)
        nose = arc - np.hypot(r - (wide - arc), z - start)
    else:
        value = (r / wide) ** 2 + ((z - start) / long) ** 2
        nose = (1.0 - value) / (2.0 * np.hypot(r / wide ** 2, (z - start) / long ** 2) + 1e-30)
    found = np.where(z > start, nose, found)
    if tail:
        slope = (wide - tail[1]) / tail[0]
        found = np.where(z < tail[0], (tail[1] + slope * z - r) / np.hypot(1.0, slope), found)
    return found


def skin(name, t):
    """Mark of the triangles on the round body, and how far each lies below it (inches)."""
    on = (np.abs(below(name, t)) < 1e-3).all(1) & ~(np.abs(t[..., 2]) < 1e-6).all(1)
    grid = np.array([(i, j, 10 - i - j) for i in range(11) for j in range(11 - i)]) / 10.0
    return on, np.abs(below(name, np.einsum("gk,tkx->tgx", grid, t[on]))).max(axis=1)


def good_to(distance, area, share):
    order = np.argsort(distance)[::-1]
    at = min(np.searchsorted(np.cumsum(area[order]), share * area.sum()), len(order) - 1)
    return 0.01 * C0 / distance[order[at]] / 1e9


def main():
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    wanted = sys.argv[3:]
    paths = sorted(pathlib.Path(sys.argv[2]).glob("*.npy"),
                   key=lambda p: (p.stem.split("_")[0], int(p.stem.split("_")[1]), p.stem))
    print(f"{'':26s} good to, GHz, on all but {' / '.join(f'{100 * s:g}%' for s in SHARES)} of the round skin")
    for path in paths:
        if wanted and path.stem not in wanted:
            continue
        name, row, method = path.stem.split("_")
        shape = MeshShape(np.load(path))
        t = shape.triangles / IN
        on, true = skin(name, t)
        own = getattr(shape, "_below_round", None)
        own = shape._off_round if own is None else own
        curved = own > 1e-7 * shape.extent
        both = on & curved
        ratio = own[on] / np.maximum(true * IN, 1e-9)
        a = [good_to(true * IN, shape.area[on], s) for s in SHARES]
        b = [good_to(own[curved], shape.area[curved], s) for s in SHARES]
        # How much of what the tab calls worst is not that bad: its worst 1%, with the true distance of the same ones.
        order = np.argsort(own * both)[::-1]
        worst = order[:max(1, np.searchsorted(np.cumsum(shape.area[order]), 0.01 * shape.area[curved].sum()))]
        place = np.full(len(t), np.nan); place[on] = true * IN
        print(f"{name:10s}{row:>3s} {method:9s}  true {' / '.join(f'{x:5.2f}' for x in a)}   the tab's measure "
              f"{' / '.join(f'{x:5.2f}' for x in b)}   measure over truth: median {np.median(ratio):.2f}, in its worst 1% "
              f"{np.nanmedian(own[worst] / place[worst]):.2f}; round skin by the tab {shape.area[curved].sum() / shape.area[on].sum():.2f} "
              f"of the true one", flush=True)


if __name__ == "__main__":
    main()
