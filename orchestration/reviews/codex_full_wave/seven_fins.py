"""seven_fins.py: the vehicle with four canards, one of its four tail fins removed, so that one mirror plane is left.

seven_fins.py OUT.npy

Made from ``accuracy_goal/drawings/cad_canards.npy`` as Codex's handoff describes it: the tail fin at +x goes, two flats of
the round body close the hole, and the half at +y is mirrored. OUT.npy holds closed triangles (n, 3, 3) in meters, nose at
+z and up at +x. Needs ``manifold3d`` (folder in ``CSG`` if it isn't installed).
"""
import os
import sys
from collections import Counter

import numpy as np

sys.path[:0] = [os.environ["CSG"]] if os.environ.get("CSG") else []
import manifold3d as m3  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RADIUS = 0.0762                                     # of the round body


def without_the_fin(t):
    off = np.linalg.norm(t[..., :2], axis=2)
    fin = (t[..., 2].max(axis=1) < 0.6) & (off.max(axis=1) > RADIUS + 1e-4) & (t[..., 0].mean(axis=1) > 0.05)
    points, at = np.unique(np.round(t.reshape(-1, 3), 7), axis=0, return_inverse=True)
    faces = at.reshape(-1, 3)
    ways = Counter((int(f[k]), int(f[(k + 1) % 3])) for f in faces[~fin] for k in range(3))
    rim = [(a, b) for (a, b) in ways if (b, a) not in ways]         # open: seen from one triangle only
    stations, patch = sorted({points[a][2] for a, _ in rim} | {points[b][2] for _, b in rim}), []
    for a, b in rim:                                                # each side of the hole lies on a flat of its own
        a, b = points[b], points[a]
        between = [z for z in stations if min(a[2], b[2]) <= z <= max(a[2], b[2])]
        ridge = [np.array([RADIUS, 0.0, z]) for z in (between if b[2] < a[2] else between[::-1])]
        patch += [x for x in zip([a] * len(ridge), [b] + ridge[:-1], ridge)
                  if np.linalg.norm(np.cross(x[1] - x[0], x[2] - x[0])) > 1e-14]
    return np.concatenate([points[faces[~fin]], np.array(patch)]), int(fin.sum()), len(rim)


def solid(t):
    points, at = np.unique(np.round(t.reshape(-1, 3), 7), axis=0, return_inverse=True)
    made = m3.Manifold(m3.Mesh64(points, at.reshape(-1, 3).astype(np.uint64)))
    if made.status() != m3.Error.NoError:
        raise SystemExit(f"not closed: {made.status()}")
    return made


if __name__ == "__main__":
    drawn = np.load(os.path.join(HERE, "..", "accuracy_goal", "drawings", "cad_canards.npy"))
    cut, gone, rim = without_the_fin(drawn)
    whole = solid(cut)
    half = whole.trim_by_plane((0.0, 1.0, 0.0), 0.0)
    both = half + half.mirror((0.0, 1.0, 0.0))
    mesh = both.to_mesh64()
    t = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts).astype(np.int64)]
    print(f"{gone} triangles of the fin gone, hole of {rim} edges; {len(t):,} triangles, {len(both.decompose())} solid, volume "
          f"{1e6 * solid(drawn).volume():,.2f} cm3 before, {1e6 * both.volume():,.2f} now, {1e6 * whole.volume():,.2f} before mirroring; "
          f"size {np.ptp(t.reshape(-1, 3), axis=0) / 0.0254} in")
    np.save(sys.argv[1], t)
