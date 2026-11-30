"""Part A reproductions, one job per process.  GRIM_ROOT=<main export> python parta.py <job> <out>
Jobs (fields saved as <out>.npz, record as <out>.json):
  a1_n66 | a1_g68 | a1_s95 | a1_g34 | a1_refn | a1_refg5 | a1_refg8            offset rectangles, gap 0.20 mm, 4.15 GHz
  a2_def_<order>_<depth>_<offset> | a2_rand_<order>_<depth>_<offset> | a2_refg_<offset> | a2_u
  a3_<gapmm>_<variant>   variant: q32 | q64 | proj | projgrade | refn | refg5 | refg8      twin at 15 GHz
Geometry of the rectangles, the square and the U is copied from Codex's fixture source (agreement/gap_fixtures.py,
modes/resonant.py); references and breakpoint rules are mine."""
import json, sys, time
t0 = time.perf_counter()
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "methods-survey"), str(Path(__file__).resolve().parents[1] / "precision-review")]
import fx, nystrom_pec
from fx import methods
import multi
A = np.arange(0.0, 360.0, 2.0); job, out = sys.argv[1], sys.argv[2]; rec = dict(job=job); f = {}; cc = nystrom_pec.cc
mm = 0.001
def twin(gap, dy=0.0):
    a = np.array([[-60, -20], [-.15, -20], [-.15, 20], [-60, 20.]]) * mm; b = np.array([[.15, -15], [50, -15], [50, 25], [.15, 25.]]) * mm
    b = b + np.array([(gap - 0.3) * mm, dy * mm]); return [a, b]
def chains(polys): return [([*p, p[0]], multi.PEC, 0) for p in polys]
def nystrom(polys, ghz, order, depth, split=None, near=32, inside=None):
    """nystrom_pec.Bodies, optionally on my own breakpoints (split: list of vertex arrays, one per polygon)."""
    original = methods.split_graded
    if split is not None:
        it = iter(split); methods.split_graded = lambda v, h, d: next(it)
    try: b = nystrom_pec.Bodies(polys, ghz, order, depth, 0.5, near_order=near)
    finally: methods.split_graded = original
    if inside is not None:
        b.inside = inside; col = 0
        b.Si = np.empty((len(inside), len(b.z)), complex); b.Di = np.empty_like(b.Si)
        for m in b.meshes:
            S, D = cc.layers(m, inside, b.k, near); b.Si[:, col:col + len(m.z)], b.Di[:, col:col + len(m.z)] = S, D; col += len(m.z)
    te, ext, _ = b.solve("TE", A, "chief"); tm, _, _ = b.solve("TM", A, "cfie")
    rec.update(unknowns=len(b.z), extinction=float(ext.max())); return {"TE": te, "TM": tm}, b
def ruled(polys, ghz, depth):
    st, en, _, _, r, cid = multi.place(chains(polys), {}, ghz, depth, True, 0.5); rec.update(placement=r); return [st[cid == i] for i in range(len(polys))]
def ghost_fixed(polys, ghz, ppw, depth):
    r = methods.ghost(multi.geo(chains(polys), {}, fixed=(1 / ppw, depth), ghz=ghz), ghz, A, threads=2, factorization="dense", basis_order=3); rec.update(r["info"]); return {p: r[p] for p in ("TE", "TM")}
def plain_geo(polys, density):
    return multi.geo(chains(polys), {}, density=density)
try:
    if job.startswith("a1"):
        polys = twin(0.2, -0.5); ghz = 4.15; k = job[3:]
        if k == "n66": f, _ = nystrom(polys, ghz, 6, 6)
        elif k == "n88": f, _ = nystrom(polys, ghz, 8, 8)
        elif k == "refn": f, _ = nystrom(polys, ghz, 12, 16, split=ruled(polys, ghz, 16))
        elif k == "refg5": f = ghost_fixed(polys, ghz, 5, 8)
        elif k == "refg8": f = ghost_fixed(polys, ghz, 8, 12)
        elif k in ("g68", "g34"):
            r = methods.ghost(plain_geo(polys, int(k[1:])), ghz, A, threads=1, factorization="dense", basis_order=3, mesh_grading=False); f = {p: r[p] for p in ("TE", "TM")}; rec.update(r["info"])
        elif k == "s95":
            r = methods.ghost(plain_geo(polys, 95), ghz, A, threads=1, certified=True); f = {p: r[p] for p in ("TE", "TM")}; rec.update(r["info"])
    elif job.startswith("a2"):
        parts = job.split("_"); square = 0.6 * np.array([[0., 0.], [1., 0.], [1., 1.], [0., 1.]]); f0 = cc.C0 / 2 * np.sqrt(2) * 40 / 0.6 / 1e9
        if parts[1] == "u":
            U = 0.01 * np.array([[0., 0.], [10., 0.], [10., 8.], [8., 8.], [8., 2.], [2., 2.], [2., 8.], [0., 8.]]); b = nystrom_pec.Bodies([U], 4.85, 6, 6, 0.5)
            from matplotlib.path import Path as MP
            ins = MP(U).contains_points(b.inside); rec.update(default_points=len(ins), inside_conductor=int(ins.sum()), in_air=int((~ins).sum()))
        else:
            off = float(parts[-1]); ghz = f0 * (1 + off); rec["ghz"] = ghz
            if parts[1] == "refg": f = ghost_fixed([square], ghz, 6, 8)
            else:
                o, d = int(parts[2]), int(parts[3]); inside = None
                if parts[1] == "rand": inside = 0.6 * np.random.default_rng(20261130).uniform(0.05, 0.95, (200, 2))
                f, b = nystrom([square], ghz, o, d, inside=inside); q = b.inside
                rec["probe_mode_max"] = float(np.max(abs(np.sin(40 * np.pi * q[:, 0] / 0.6) * np.sin(40 * np.pi * q[:, 1] / 0.6)))); rec["probes"] = len(q)
    elif job.startswith("a3"):
        _, gap, k = job.split("_"); polys = twin(float(gap)); ghz = 15.0
        def tips(grade):
            """My (8,10) breakpoints plus the projections of the neighbour's tips on the two facing edges."""
            base = [methods.split_graded(p, 0.5 * cc.C0 / ghz / 1e9, 10) for p in polys]; outp = []
            for i, p in enumerate(polys):
                other = polys[1 - i]; pts = []
                for a, b in zip(p, np.roll(p, -1, 0)):
                    L = np.linalg.norm(b - a); tau = (b - a) / L; on = [v for v in base[i] if abs((v - a)[0] * tau[1] - (v - a)[1] * tau[0]) < 1e-12 and -1e-12 <= np.dot(v - a, tau) < L - 1e-12]
                    s = [float(np.dot(v - a, tau)) for v in on]
                    for V in other:
                        foot = float(np.dot(V - a, tau)); dist = float(np.linalg.norm(V - a - foot * tau))
                        if dist < 0.002 and 1e-9 < foot < L - 1e-9:
                            s.append(foot)
                            if grade: g = 0.5 * cc.C0 / ghz / 1e9 * 0.5 ** np.arange(1, 13); s += [x for x in np.r_[foot - g, foot + g] if 0 < x < L]
                    s = np.unique(s); s = s[np.r_[True, np.diff(s) > 1e-9]]; pts += [a + x * tau for x in s]
                outp.append(np.array(pts))
            return outp
        if k == "q32": f, _ = nystrom(polys, ghz, 8, 10)
        elif k == "q64": f, _ = nystrom(polys, ghz, 8, 10, near=64)
        elif k == "proj": f, _ = nystrom(polys, ghz, 8, 10, split=tips(False))
        elif k == "projgrade": f, _ = nystrom(polys, ghz, 8, 10, split=tips(True))
        elif k == "refn": f, _ = nystrom(polys, ghz, 10, 14, split=ruled(polys, ghz, 14))
        elif k == "refg5": f = ghost_fixed(polys, ghz, 5, 8)
        elif k == "refg8": f = ghost_fixed(polys, ghz, 8, 12)
    rec["ok"] = True
except Exception as exc:
    rec.update(ok=False, refusal=type(exc).__name__ + ": " + str(exc)[:300])
np.savez(out + ".npz", **f); rec["inner_wall_s"] = time.perf_counter() - t0
json.dump(rec, open(out + ".json", "w"), indent=1, default=str); print(out, {k: v for k, v in rec.items() if k not in ("placement",)})
