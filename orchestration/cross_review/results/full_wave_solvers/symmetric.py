"""symmetric.py BOARD CODEX_FOLDER NAME GHZ [quality]: one of the four vehicle drawings, made exactly symmetric, in the mesh stage of
Codex's solver. The half at +y is mirrored, as seven_fins.py does. Needs manifold3d."""
import os, sys
os.environ["OPENBLAS_NUM_THREADS"] = "1"
import numpy as np
board, tree, name, ghz, *q = sys.argv[1:]
sys.path[:0] = [board + "/orchestration/reviews/codex_full_wave", tree]
import seven_fins as s
from fullwave import solve
drawn = np.load(f"{board}/orchestration/reviews/accuracy_goal/drawings/cad_{name}.npy")
half = s.solid(drawn).trim_by_plane((0., 1., 0.), 0.)
mesh = (half + half.mirror((0., 1., 0.))).to_mesh64()
t = np.asarray(mesh.vert_properties)[:, :3][np.asarray(mesh.tri_verts).astype(np.int64)][:, :, [1, 2, 0]]
for what, body in (("as drawn", drawn[:, :, [1, 2, 0]]), ("made symmetric", t)):
    try:
        d = solve(body, [float(ghz)], [0.], [0.], plan=True, progress=None, options=dict(quality=q[0] if q else "standard"))[0]
        said = f"ok, {d['dof']:,} currents in {d['sectors']} sectors, {d['estimated_bytes'] / 1e9:.1f} GB, {d['estimated_seconds']:.0f} s"
    except (ValueError, MemoryError) as x:
        said = f"REFUSED {x}"
    print(f"{name} {ghz} GHz {what} ({len(body):,} triangles): {said}", flush=True)
