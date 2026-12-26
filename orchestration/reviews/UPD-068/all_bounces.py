"""The automatic number of bounces of the PO solver against answers that share nothing with it.

    all_bounces.py CHECKOUT [PART,PART] [OLD_CHECKOUT]

same     with six bounces chosen every field is that of the version before (OLD_CHECKOUT), to the last digit, and so is automatic where no ray
         bounces more often. Bodies with corners, a channel, a duct, a small aircraft, a round body, each bare and coated.
ducts    two rectangular ducts, 2.5 widths deep, against my own full-wave solver (../UPD-042_043/full_wave_box.py), with six bounces and all.
left     what a chosen number is said to leave out, against the rays of the view, and against rays that this script follows itself.
rays     the rays of the view against this script's own: where each one bounces, how often, and where it leaves. Flat faces, reversed pieces, a
         sheet with its normals flipped; a ball and a round duct with the exact normals of the shape.
time     how long looks take with six bounces and with all: an aircraft, a duct, a ball with a hole, two plates close together.
Ends with ALL RIGHT or the number of points to look at. With CACHE=FOLDER the full-wave results are kept there for the next run.
"""
import math
import os
import subprocess
import sys
import time
from pathlib import Path

for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(name, "4" if "ducts" in " ".join(sys.argv) else "1")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TREE = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(TREE), str(TREE / "tools/GHOST")]
sys.path[2:2] = [str(HERE.parent / "UPD-045"), str(HERE.parent / "UPD-042_043")]
import numpy as np

from ghost_backend.assembly import mesh_estimate
from ghost_backend.assembly.line_expansion import C0
from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape
from ghost_backend.geometry.frames import to_axis_frame

BAD = []


def judge(right, text):
    print(f"{'right' if right else 'LOOK '} {text}", flush=True)
    if not right:
        BAD.append(text)


def level(field):
    return 10.0 * math.log10(4.0 * math.pi * np.mean(np.abs(field) ** 2) + 1e-30)


def bodies():
    """Closed bodies in meters, in the CAD frame, for 10 GHz."""
    from corner_bodies import BODIES, blocks, turned
    from full_wave_box import WAVE
    found = {}
    for name, (lines, filled, _into, position) in BODIES.items():
        found[name] = turned(blocks([np.array(line) * WAVE for line in lines],
                                    lambda x, y, z: filled(x / WAVE, y / WAVE, z / WAVE)), position)
    r, t, depth = 1.2 * WAVE, .12 * WAVE, 3.0 * WAVE
    found["round duct"] = around([(0, 2.8 * WAVE), (r + t, 2 * WAVE), (r + t, -depth), (r, -depth), (r, 0), (0, 0)], 48)
    return found


def around(profile, sides):
    """A body of revolution, its axis along the nose."""
    turn = 2 * np.pi * np.arange(sides) / sides
    ring = np.array([np.column_stack([radius * np.cos(turn), np.full(sides, axis), -radius * np.sin(turn)]) for radius, axis in profile])
    a, b = ring[:-1], ring[1:]
    c, d = np.roll(b, -1, axis=1), np.roll(a, -1, axis=1)
    mesh = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    area = np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1)
    return mesh[area > 1e-10 * area.max()]


def looks(count, seed=0):
    way = np.random.default_rng(seed).normal(size=(count, 3))
    return way / np.linalg.norm(way, axis=1)[:, None]


# ---------------------------------------------------------------- same

SKIN = np.array([.55 + .2j])


def fields_of_all(bounces):
    """{body, skin: (field, most bounces)} with this number, or with what the version does by itself."""
    found = {}
    for name, mesh in bodies().items():
        shape = MeshShape(to_axis_frame(mesh))
        options = {} if bounces == "own" else {"bounces": bounces}
        body = MeshBody(shape, **options)
        for skin, more in (("bare", {}), ("coated", {"impedance": SKIN})):
            way = looks(16 if skin == "bare" else 6)
            field = body.fields(way, [10.0], **more)
            found[f"{name}, {skin}"] = field, getattr(body, "most_bounces", np.zeros(len(way), int))
    return found


def same():
    if OLD is None:
        return print("      same: give the version before as the third argument")
    code = (f"import sys; sys.argv=['x',{str(OLD)!r}]; sys.path.insert(0,{str(HERE)!r}); import all_bounces as a, numpy as np; "
            "found=a.fields_of_all('own'); np.savez(sys.stdout.buffer, **{k: v[0] for k, v in found.items()})")
    import io
    before = np.load(io.BytesIO(subprocess.run([sys.executable, "-W", "ignore", "-c", code], check=True, stdout=subprocess.PIPE).stdout))
    six, every = fields_of_all(6), fields_of_all(None)
    for name, (field, _most) in six.items():
        far = np.abs(field - before[name]).max() / np.abs(before[name]).max()
        now, most = every[name]
        few = most <= 6
        apart = np.abs(now - before[name])[few].max(initial=0.) / np.abs(before[name]).max()
        judge(far == 0. and apart == 0., f"same, {name}: six bounces {far:.1e} of the peak from before; automatic {apart:.1e} at the {few.sum()} of {len(few)} looks "
              f"with up to six, and there are at most {most.max()}; at the others the level moves by "
              + (f"{level(now[~few, 0, :2]) - level(before[name][~few, 0, :2]):+.1f} dB" if (~few).any() else "nothing"))


# ---------------------------------------------------------------- ducts

def ducts():
    from corner_bodies import blocks, turned
    from full_wave_box import WAVE, FullWave, radar
    azimuth = np.arange(0., 360., 2.)
    for name, wide, high, deep, position in (("square, 1.5 by 1.5 wavelengths, 3.75 deep", 1.5, 1.5, 3.75, (15., 10., 12.)),
                                             ("flat, 2.0 by 1.2 wavelengths, 4 deep", 2.0, 1.2, 4.0, (-20., 8., 25.))):
        wall = .25
        lines = ([0, wall, wall + wide, 2 * wall + wide], [0, deep, deep + .8], [0, wall, wall + high, 2 * wall + high])
        filled = lambda x, y, z: y > deep or not (wall < x < wall + wide and wall < z < wall + high)
        kept = Path(os.environ["CACHE"], "duct_" + name.split(",")[0] + ".npy") if os.environ.get("CACHE") else None
        scaled = [np.array(line) * WAVE for line in lines]
        inside = lambda x, y, z: filled(x / WAVE, y / WAVE, z / WAVE)
        begun = time.time()
        if kept and kept.exists():
            true = np.load(kept)
        else:
            solver = FullWave(turned(blocks(scaled, inside, WAVE / 7.5), position))
            true = np.stack([solver.fields(*radar(azimuth, elevation)) for elevation in (0., 30.)], 1)
            if kept:
                np.save(kept, true)
        took = time.time() - begun
        shape = MeshShape(to_axis_frame(turned(blocks(scaled, inside), position)))
        way = np.stack([radar(azimuth, elevation)[0] for elevation in (0., 30.)], 1)
        found, most = {}, None
        for count in (1, 6, 12, None):
            body = MeshBody(shape, bounces=count)
            found[count] = body.fields(to_axis_frame(way.reshape(-1, 3)), [10.0]).reshape(*way.shape[:2], 3)
            most = body.most_bounces.max()
        # The opening faces the tail, -y in the body's own axes.
        off_axis = np.degrees(np.arccos(np.clip(-(way @ turned(np.eye(3), position).T)[..., 1], -1, 1)))
        print(f"      {name}: the full-wave solution took {took:.0f} s; at most {most} bounces")
        for low, high_ in ((0, 70), (0, 30), (30, 50), (50, 70)):
            use = (off_axis >= low) & (off_axis < high_)
            row = {count: [level(x[use][:, c]) - level(true[use][:, c]) for c in (0, 1, 2)] for count, x in found.items()}
            text = "; ".join(f"{count or 'all'}: " + "/".join(f"{x:+.1f}" for x in off) for count, off in row.items())
            good = low or max(map(abs, row[None][:2])) < 4. and np.abs(row[None][:2]).max() <= np.abs(row[6][:2]).max() + .5
            judge(good, f"duct {name}, {low} to {high_} degrees off its axis ({use.sum()} looks): exact {level(true[use][:, 0]):.1f}/{level(true[use][:, 1]):.1f}/"
                  f"{level(true[use][:, 2]):.1f} dBsm, VV/HH/VH off by {text} dB")


# ---------------------------------------------------------------- rays of my own

def own_rays(mesh, start, ray, most=60, normal=None):
    """Follow rays by hand: (bounces, points, direction at the end). ``mesh`` faces outward by its winding; ``normal(points, face)`` turns them."""
    a, e, f = mesh[:, 0], mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]
    plane = np.cross(e, f)
    plane /= np.linalg.norm(plane, axis=1)[:, None]
    size = np.ptp(mesh.reshape(-1, 3), axis=0).max()
    count, points = np.zeros(len(start), int), np.full((len(start), most, 3), np.nan)
    going, start, ray, last = np.arange(len(start)), start.copy(), ray.copy(), np.full(len(start), -1)
    end = ray.copy()
    for bounce in range(most):
        if not len(going):
            break
        best, face = np.full(len(going), np.inf), np.full(len(going), -1)
        for at in range(0, len(mesh), 256):
            some = slice(at, at + 256)
            p = np.cross(ray[:, None], f[some])
            det = np.einsum("ntj,tj->nt", p, e[some])
            with np.errstate(all="ignore"):
                back = start[:, None] - a[some]
                u = np.einsum("ntj,ntj->nt", back, p) / det
                q = np.cross(back, e[some])
                v = np.einsum("ntj,nj->nt", q, ray) / det
                t = np.einsum("ntj,tj->nt", q, f[some]) / det
            t[~((u > -1e-9) & (v > -1e-9) & (u + v < 1 + 1e-9) & (t > 1e-7 * size))] = np.inf
            near = t.argmin(1)
            t = t[np.arange(len(t)), near]
            closer = t < best
            best[closer], face[closer] = t[closer], near[closer] + at
        hit = np.isfinite(best) & (np.einsum("ij,ij->i", ray, plane[face]) < 0)
        end[going[~np.isfinite(best)]] = ray[~np.isfinite(best)]
        end[going[np.isfinite(best) & ~hit]] = 0.
        going, start, ray, face = going[hit], start[hit] + best[hit, None] * ray[hit], ray[hit], face[hit]
        points[going, bounce], count[going] = start, count[going] + 1
        turn = plane[face] if normal is None else normal(start, face)
        ray = ray - 2 * np.einsum("ij,ij->i", ray, turn)[:, None] * turn
    return count, points, end


def compared(name, mesh, given, azimuth, elevation, flip=False, normal=None, near=3e-5, most_off=0.):
    from full_wave_box import nose_azimuth
    from ghost_backend.assembly.ray_view import RayView
    size = np.ptp(mesh.reshape(-1, 3), axis=0).max()
    paths = RayView(given, flip_normals=flip).paths(azimuth + nose_azimuth(), elevation)         # azimuth counts from the nose here
    if not len(paths.bounces):
        return judge(False, f"rays, {name}: none hit the body")
    first = paths.points[:, 0]
    count, points, end = own_rays(mesh, first + 3 * size * paths.toward, np.tile(-paths.toward, (len(first), 1)), normal=normal)
    # Rays that run along a joint may go to either side of it.
    alike = count == paths.bounces
    reach = min(points.shape[1], paths.points.shape[1])
    gap = np.nanmax(np.where(np.isnan(points[alike, :reach]), 0., np.abs(points[alike, :reach] - np.nan_to_num(paths.points[alike, :reach]))).max(axis=(1, 2)), initial=0.) / size
    turned = np.abs(end[alike] - paths.leaving[alike]).max(axis=1)
    judge(np.mean(~alike) <= max(.003, most_off) and gap < near and np.quantile(turned, 1 - max(.003, most_off)) < 100 * near,
          f"rays, {name}: {len(first)} rays, up to {paths.bounces.max()} bounces; {100 * np.mean(~alike):.2f} % bounce more or less often than mine, the places "
          f"differ by up to {gap:.1e} of the size, the directions at the end by {np.quantile(turned, .997):.1e}")


def rays():
    turn = np.random.default_rng(5)
    for name, mesh in bodies().items():
        if name == "round duct":
            continue
        for azimuth, elevation in turn.uniform((-180, -60), (180, 60), (2, 2)).round(1):
            compared(f"{name} from {azimuth:g}/{elevation:g}", mesh, mesh, azimuth, elevation)
        mixed = mesh.copy()
        mixed[::3] = mixed[::3, ::-1]
        compared(f"{name}, every third triangle drawn the other way around", mesh, mixed, 200., 25.)
    # A corner of two sheets that is drawn from its back, and flipped by the user.
    corner = np.array([[[0, 0, 0], [0, 0, 1], [1, 0, 1]], [[0, 0, 0], [1, 0, 1], [1, 0, 0]], [[0, 0, 0], [0, 1, 0], [0, 1, 1]], [[0, 0, 0], [0, 1, 1], [0, 0, 1]]], float)
    compared("a corner of sheets, flipped", corner, corner[:, ::-1], -40., 5., flip=True)
    ball = around([(np.sin(t), np.cos(t)) for t in np.linspace(0, np.pi, 61)], 120)
    compared("a ball, with its own normals", ball, ball, 33., 12., normal=lambda p, face: p / np.linalg.norm(p, axis=1)[:, None], near=2e-3)

    def of_a_tube(point, face):
        """Exact normals of the wall and of the end of the round duct below."""
        out = np.zeros_like(point)
        wall = np.abs(np.hypot(point[:, 0], point[:, 2]) - 1) < .01
        out[wall] = -point[wall] / np.hypot(point[wall, 0], point[wall, 2])[:, None]
        out[wall, 1], out[~wall, 1] = 0., -1.
        return out
    tube = around([(1, -5), (1, 0), (0, 0)], 180)
    compared("a round tube with an end, 2.5 widths deep, with its own normals", tube, tube, 150., 10., normal=of_a_tube, near=.2, most_off=.05)


# ---------------------------------------------------------------- left

def left():
    from ghost_backend.assembly.ray_view import RayView
    turn, off = np.random.default_rng(6), []
    for name, mesh in bodies().items():
        shape, view = MeshShape(to_axis_frame(mesh)), RayView(mesh)
        choice = turn.uniform((-180, -50), (180, 50), (5, 2)).round(1)
        paths = [view.paths(*look) for look in choice]
        way = to_axis_frame(np.array([each.toward for each in paths]))
        row = []
        for count in (2, 4, 9):
            body = MeshBody(shape, bounces=count)
            body.fields(way, [10.0])
            shown = np.array([each.share(count + 1) for each in paths])
            row.append((count, np.abs(body.left_over - shown).max(), body.left_over.max()))
        every = MeshBody(shape)
        every.fields(way, [10.0])
        most = np.array([each.bounces.max() for each in paths])
        worst = max(row, key=lambda x: x[1])
        judge(worst[1] < .04, f"left, {name}: what is said to be left out differs by at most {100 * worst[1]:.1f} % of the lit part from the rays of the view "
              f"(after {worst[0]} bounces); up to {100 * max(x[2] for x in row):.0f} % are left out; most bounces {every.most_bounces.tolist()}, in the view {most.tolist()}")


# ---------------------------------------------------------------- time

def trouble():
    from corner_bodies import blocks
    from full_wave_box import WAVE
    plates = blocks([np.array(line) * WAVE for line in ([0, 10], [0, .3, .8, 1.1], [0, .3, 10])], lambda x, y, z: not (y / WAVE > .3 and y / WAVE < .8 and z / WAVE > .3))
    angle = np.linspace(np.radians(25), np.pi, 40)
    inner, outer = 4 * WAVE, 4.3 * WAVE
    ball = around([(outer * np.sin(t), outer * np.cos(t)) for t in angle[::-1]][::-1] + [(0, -outer)][:0], 80)
    shell = np.concatenate([ball, around([(inner * np.sin(t), inner * np.cos(t)) for t in angle], 80)[:, ::-1],
                            around([(inner * np.sin(angle[0]), inner * np.cos(angle[0])), (outer * np.sin(angle[0]), outer * np.cos(angle[0]))], 80)])
    return {"two plates 10 wavelengths long, half a wavelength apart": plates, "a hollow ball 8 wavelengths wide with a hole": shell}


def timing():
    from ghost_backend.execution.options import fresh_cpu_budget
    whole = {name: mesh for name, mesh in bodies().items() if name in ("aircraft", "duct", "round duct")}
    whole.update(trouble())
    for name, mesh in whole.items():
        shape, row = MeshShape(to_axis_frame(mesh)), {}
        way = looks(64 if len(shape.triangles) < 1000 and name in ('aircraft', 'duct') else 6, 3)
        for count in (6, None):
            body = MeshBody(shape, bounces=count)
            begun = time.perf_counter()
            field = body.fields(way, [10.0])
            row[count] = time.perf_counter() - begun, body.most_bounces.max(), body.left_over.max(), field
        slower = row[None][0] / row[6][0]
        judge(slower < 6, f"time, {name} ({len(shape.triangles)} triangles): {len(way)} looks {row[6][0]:.1f} s with six bounces, {row[None][0]:.1f} s with all ({slower:.1f} times as long, up to {row[None][1]} bounces, "
              f"at most {100 * row[6][2]:.0f} % left out after six and {100 * row[None][2]:.2f} % after all; level {level(row[None][3][:, 0, :2]) - level(row[6][3][:, 0, :2]):+.2f} dB; "
              f"{fresh_cpu_budget(interactive=True)} threads)")


OLD = Path(sys.argv[3]).resolve() if len(sys.argv) > 3 else None

if __name__ == "__main__":
    parts = dict(same=same, ducts=ducts, left=left, rays=rays, time=timing)
    for name in (sys.argv[2].split(",") if len(sys.argv) > 2 else parts):
        begun = time.time()
        parts[name]()
        print(f"      ({name}: {time.time() - begun:.0f} s)", flush=True)
    print("ALL RIGHT" if not BAD else f"{len(BAD)} TO LOOK AT")
