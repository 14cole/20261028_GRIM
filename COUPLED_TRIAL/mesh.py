"""Collect counts only. The public solver never leaves plan=True."""
from pathlib import Path
from time import perf_counter
import hashlib
import math
import subprocess
import sys
import tempfile

import numpy as np
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[1]
BRIEF = "013e9a54b870e5fcdcd420dc47fd2c5656004850"
FULL = "a1811dae6320b2eb417298e8dfd7bee7c9331fcb"
NAMES = ("codex", "canards", "cruise", "cruciform", "seven")


def geometry(t, h):
    """Extract barrel radius, connected fin roots and the outer meridian."""
    r = np.linalg.norm(t[:, :, :2], axis=2)
    values, count = np.unique(r.round(6), return_counts=True)
    radius = values[count.argmax()]
    outside = r > radius + 1.e-4
    fins = t[outside.any(1)]
    # Merge overlapping axial extents of fin triangles to identify stations.
    extents = []
    for lo, hi in sorted(zip(fins[:, :, 2].min(1), fins[:, :, 2].max(1))):
        if extents and lo <= extents[-1][1]:
            extents[-1][1] = max(hi, extents[-1][1])
        else:
            extents.append([lo, hi])
    roots = fins[np.linalg.norm(fins[:, :, :2], axis=2) <= radius + 1.e-4, 2]
    belts = []
    for lo, hi in extents:
        z = roots[(roots >= lo) & (roots <= hi)]
        belts.append((z.min()-h, z.max()+h))
    assert 0 < belts[0][0] and belts[-1][1] < t[:, :, 2].max()
    assert all(a[1] < b[0] for a, b in zip(belts, belts[1:]))
    # All five hulls have a convex meridian, a flat base and an axial nose.
    p = np.column_stack((t[:, :, 2][~outside], r[~outside])).round(7)
    p = np.vstack(([0., 0.], p))
    hull = p[ConvexHull(p).vertices]
    base = hull[hull[:, 0] == 0, 1].max()
    outer = hull[hull[:, 0] > 0]
    profile = np.vstack(([0., base], outer[outer[:, 0].argsort()]))
    assert profile[-1, 1] == 0 and np.all(np.diff(profile[:, 0]) > 0)
    return float(radius), belts, profile


def rings(profile, belts, ghz):
    # Follow the piecewise linear meridian, inserting the cut planes.
    z, r = profile.T
    bounds = [0., *np.ravel(belts), z[-1]]
    order5, _ = np.polynomial.legendre.leggauss(5)
    step = .0508/16 * 10/ghz
    intervals = exact = far = 0
    for start, end in zip(bounds[::2], bounds[1::2]):
        knots = np.r_[start, z[(z > start) & (z < end)], end]
        path = np.column_stack((knots, np.interp(knots, z, r)))
        if start == 0:
            path = np.vstack(([0., 0.], path))
        count = kept = 0
        for p, q in zip(path, path[1:]):
            n = math.ceil(np.linalg.norm(q-p)/step)
            offsets = (np.arange(n)[:, None] + (1+order5)/2)/n
            points = p[0] + (q[0]-p[0])*offsets
            close = np.zeros(points.shape, dtype=bool)
            for lo, hi in belts:
                close |= (lo-.130 <= points) & (points <= hi+.130)
            count += n
            kept += int(close.sum())
        intervals += count
        exact += kept
        # One interpolated block per remaining piece. R18 center had rank 41.
        far += min(41, 5*count-kept)
    return intervals, exact, far


def sources(t):
    """Round 6 mix.source and the pinned seven-point rule, positions only."""
    q = [[1/3]*3] + [np.roll([a, a, 1-2*a], j)
                     for a in (.470142064105115, .101286507323456) for j in range(3)]
    x = np.einsum("qa,tac->tqc", q, t).reshape(-1, 3)
    pos = np.column_stack((np.linalg.norm(x[:, :2], axis=1), x[:, 2]))
    return len(np.unique(pos.round(13), axis=0))


def counts(t, grid, d, elapsed, name, expanded):
    """CAD and generated surface, respectively in CAD and solver axes."""
    g = int(d["ghz"])
    radius, belts, profile = geometry(t, d["target_m"])
    intervals, near, far = rings(profile, belts, g)
    # A mesh-density proxy for an open belt. The field code needs level seams.
    grid = np.ascontiguousarray(grid[:, :, [2, 0, 1]])
    assert 3*len(grid) == 2*d["dof"]
    mid = grid.mean(axis=1)
    use = np.linalg.norm(mid[:, :2], axis=1) > radius + .0001
    for lo, hi in belts:
        use |= (mid[:, 2] >= lo) & (mid[:, 2] <= hi)
    # Independent sensitivity check, dropping the entire belt and root strip.
    outboard = np.linalg.norm(grid[:, :, :2], axis=2).min(1) > radius + .001
    assert not (outboard & ~use).any()
    band = grid[use]
    vertices, ids = np.unique(band.reshape(-1, 3), axis=0, return_inverse=True)
    ids = ids.reshape(-1, 3)
    edges, mult = np.unique(np.sort(np.stack((ids, np.roll(ids, 1, axis=1)), axis=2)
                                   .reshape(-1, 2), axis=1), axis=0, return_counts=True)
    rim = int((mult == 1).sum())
    assert mult.max() == 2 and 2*len(edges) == 3*len(band)+rim
    sizes = [len(edges)]
    if d["sectors"] == 2:
        fixed = int((np.abs(vertices[edges, 1]) < 1.e-10).all(1).sum())
        assert (len(edges)-fixed) % 2 == 0
        sizes = [(len(edges)-fixed)//2, (len(edges)+fixed)//2]
    assert len(sizes) == d["sectors"] and sum(d["sizes"]) == d["dof"]
    h = d["hierarchy"]
    # Recover the uncapped estimate and remove host-dependent spill time.
    # Reapply the solver's disk rule at 24 decimal GB in trial.py.
    sweep = d["sweep_bytes"]
    incore = h.get("in_memory_forecast", h["estimate"]) + sweep
    cost = d["estimated_seconds"]
    if "in_memory_forecast" in h:
        cost -= (incore-d["estimated_bytes"])*(2+math.ceil(724/h["chunk"]))/450e6
    assert cost > 0 and d["algorithm"] == "axial" and "angular_plan" not in d
    assert "fin_refinement" in d and "tip_refinement" in d
    return dict(body=name, GHz=g, cad_sha256=hashlib.sha256(t.tobytes()).hexdigest(),
                expanded=expanded, preflight_s=round(elapsed, 4), radius=radius,
                belts=np.round(belts, 8).tolist(), triangles=len(band), rim=rim,
                band_sizes=sizes, sources=sources(band), intervals=intervals,
                outboard_triangles=int(outboard.sum()), outboard_sources=sources(grid[outboard]),
                near_rows=near, far_rows=far, fw_sizes=d["sizes"], fw_rows=d["rows"],
                fw_incore=incore, fw_min=h["minimum_with_disk"]+sweep,
                fw_disk=d["estimated_disk_bytes"], chunk=h["chunk"],
                fw_compute_s=round(cost, 5))


def extract(dest, commit, paths):
    def git(*args, **kw):
        return subprocess.run(["git", *args], cwd=ROOT, **kw)
    if git("cat-file", "-e", commit+"^{commit}", stderr=subprocess.DEVNULL).returncode:
        git("fetch", "--no-tags", "--no-write-fetch-head", "--depth=1",
            "--filter=blob:none", "origin", commit, check=True)
    archive = dest/"inputs.tar"
    git("archive", "-o", str(archive), commit, *paths, check=True)
    subprocess.run(["tar", "-xf", archive, "-C", dest], check=True)


def rebuild(cases):
    with tempfile.TemporaryDirectory() as temp:
        dest = Path(temp).resolve()
        root = "orchestration/reviews/accuracy_goal"
        extract(dest, BRIEF, [f"{root}/drawings/cad_{n}.npy" for n in NAMES[:-1]])
        extract(dest, FULL, ["tools/FULL_WAVE/"+p for p in ("fullwave", "checks")])
        sys.path.insert(0, str(dest/"tools/FULL_WAVE"))
        from checks import vehicles as v, vehicle_sizes
        from fullwave import solver
        v.ROOT = dest/root
        preflight, remesh = solver._preflight, solver.symmetric_mesh

        def capture(*args, **kw):
            nonlocal grid
            p = preflight(*args, **kw)
            grid = p.mesh.triangles
            return p

        def expanded_mesh(*args, **kw):
            # Count transient splits even above the shipping guard. Plan only.
            kw["max_faces"] *= 4
            return remesh(*args, **kw)

        solver._preflight = capture
        opts = dict(threads=4, algorithm="axial", spacing=.154, grading=.50,
                    fin_refine=True, tip_refine=True, share=.01, scratch_dir=temp,
                    scratch_gb=1000., pack_scratch=True, cache_waves=True, align=False)
        try:
            for name, g in cases:
                t = vehicle_sizes.missing_fin() if name == "seven" else v.drawing(name)
                for expanded in (False, True):
                    solver.symmetric_mesh = expanded_mesh if expanded else remesh
                    grid = None
                    start = perf_counter()
                    try:
                        d = solver.solve(v.orient(t), [g], v.AZ, v.EL, options=opts,
                                         plan=True, progress=None)[0]
                    except ValueError as exc:
                        if expanded or "Meshing would exceed" not in str(exc):
                            raise
                        continue
                    elapsed = perf_counter()-start
                    yield counts(t, grid, d, elapsed, name, expanded)
                    break
        finally:
            solver._preflight, solver.symmetric_mesh = preflight, remesh
