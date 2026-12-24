"""The bounces of the body estimate in cases with a known answer: a dish with its focus, sheets drawn on both sides, long thin triangles, deep ducts, ridges.

    bounce_cases.py CHECKOUT [CASE,CASE]

dish      a round dish whose rays pass a point focus on their way to a plate. The mesh points stand in rows or scattered within the same
          surface, which must not matter.
sheets    a corner of two plates without thickness, drawn on both sides in different ways, seen from its inside and its outside. The answer
          is that of the same plates drawn on one side only.
thin      two swept wings drawn as one strip of long thin triangles, against the same surface in short ones: same field, and how much slower.
cancel    how long Cancel takes while the search for hiding parts is under way.
ducts     hollow tails, against the exact field of the round body from GHOST's own solver.
ridge     a corner of flat faces, one with a shallow ridge. How the same faces are cut into triangles must not matter.
Ends with ALL RIGHT or the number of points to look at.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(name, "1")
sys.dont_write_bytecode = True
TREE = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(TREE), str(TREE / "tools/GHOST")]
import numpy as np

from ghost_backend.assembly import mesh_estimate
from ghost_backend.assembly.line_expansion import C0
from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape

BAD = []


def judge(name, right, text):
    print(f"{'right' if right else 'LOOK '} {name}: {text}", flush=True)
    if not right:
        BAD.append(name)


def toward(theta, phi=0.0):
    theta, phi = np.radians(theta), np.radians(phi)
    return np.stack(np.broadcast_arrays(np.sin(theta) * np.cos(phi), np.sin(theta) * np.sin(phi), np.cos(theta)), axis=-1).reshape(-1, 3)


def level(field):
    return 10 * np.log10(4 * np.pi * np.mean(np.abs(field) ** 2) + 1e-30)


def round_mesh(profile, sides):
    """A body of revolution about z."""
    turn = 2 * np.pi * np.arange(sides) / sides
    ring = np.array([np.column_stack([radius * np.cos(turn), radius * np.sin(turn), np.full(sides, axis)]) for radius, axis in profile])
    a, b = ring[:-1], ring[1:]
    c, d = np.roll(b, -1, axis=1), np.roll(a, -1, axis=1)
    mesh = np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3)])
    area = np.linalg.norm(np.cross(mesh[:, 1] - mesh[:, 0], mesh[:, 2] - mesh[:, 0]), axis=1)
    return mesh[area > 1e-10 * area.max()]


def exact(profile, ghz, aspects):
    """(VV, HH) of a round metal body from GHOST's own solver for them."""
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    text = "title: b\nsegment: body 2\nproperties: 2 -20 0 0 0\n" + "".join(
        f"{r0:.9g} {z0:.9g} {r1:.9g} {z1:.9g}\n" for (r0, z0), (r1, z1) in zip(profile, profile[1:]))
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "body.geo"
        path.write_text(text)
        snapshot = load_geometry_snapshot(str(path), {})
    solved = solve_monostatic_rcs_bor(snapshot[0] if isinstance(snapshot, tuple) else snapshot, [ghz], list(aspects), geometry_units="meters")
    return np.stack([[complex(r["rcs_amp_real"], r["rcs_amp_imag"]) for r in solved["co_solved_samples"][n]] for n in ("VV", "HH")], 1)


def dish():
    """A round dish that sends its focus onto a plate and back, with its mesh points in rows or scattered within the same surface."""
    ghz, wide, radius, rng = 10.0, 0.2, 0.5, np.random.default_rng(1)
    for tilt in (10.0, 20.0):
        high = 0.2 / np.tan(np.radians(tilt))
        wall = plate((-0.2, -0.3, 0.4 * high), (0, 0.6, 0), (0, 0, 1.2 * high), 2)
        looks, row = toward([tilt - 1, tilt, tilt + 1]), {}
        for cells in (8, 24, 64):
            for name, move in (("rows", 0.0), ("scattered", 0.3)):
                a, b = np.meshgrid(*[np.linspace(-wide / 2, wide / 2, cells + 1)] * 2, indexing="ij")
                a[1:-1, 1:-1] += rng.uniform(-1, 1, (cells - 1,) * 2) * move * wide / cells
                b[1:-1, 1:-1] += rng.uniform(-1, 1, (cells - 1,) * 2) * move * wide / cells
                point = np.stack([a, b, (a * a + b * b) / (2 * radius)], -1)
                p, q, r, s = point[:-1, :-1], point[1:, :-1], point[1:, 1:], point[:-1, 1:]
                skin = np.concatenate([np.stack([p, q, r], 2).reshape(-1, 3, 3), np.stack([p, r, s], 2).reshape(-1, 3, 3)])
                shape = MeshShape(np.concatenate([skin, wall]))
                both, one = (MeshBody(shape, bounces=n).fields(looks, [ghz])[:, 0, 1] for n in (2, 1))
                row[cells, name] = level(both - one)
        off = {cells: row[cells, "scattered"] - row[cells, "rows"] for cells in (8, 24, 64)}
        judge(f"dish and plate, {tilt:g} degrees", max(map(abs, off.values())) < 1.2, "second bounce with scattered points against points in rows: "
              + ", ".join(f"{off[cells]:+.1f} dB ({cells} x {cells} cells)" for cells in off))


def plate(corner, along, up, count=1, other=False):
    corner, along, up = (np.array(part, float) for part in (corner, along, up))
    out = []
    for i in range(count):
        for j in range(count):
            c, a, u = corner + along * i / count + up * j / count, along / count, up / count
            out += [[c, c + a, c + u], [c + a, c + a + u, c + u]] if other else [[c, c + a, c + a + u], [c, c + a + u, c + u]]
    return np.array(out)


def sheets():
    width = 0.5
    first = lambda **o: plate((0, 0, -.2), (0, 0, .4), (width, 0, 0), **o)          # faces +y
    second = lambda **o: plate((0, 0, -.2), (0, width, 0), (0, 0, .4), **o)         # faces +x
    rng = np.random.default_rng(3)
    theta, inside = rng.uniform(65, 115, 24), rng.uniform(12, 78, 24)
    turned = lambda mesh: mesh[:, ::-1]
    front, back = np.concatenate([first(), second()]), turned(np.concatenate([first(), second()]))
    other = turned(np.concatenate([first(other=True), second(other=True)]))
    finer = turned(np.concatenate([first(count=3), second(count=3)]))
    drawn = {"same triangles, inside first": np.concatenate([front, back]), "same triangles, outside first": np.concatenate([back, front]),
             "other diagonal on the outside": np.concatenate([front, other]), "outside in smaller triangles": np.concatenate([front, finer])}
    # From outside, two such plates are no corner; four plates in a cross have one on every side.
    cross = [plate((0, 0, -.2), (0, 0, .4), (-width, 0, 0)), plate((0, 0, -.2), (0, -width, 0), (0, 0, .4))]
    good = MeshBody(MeshShape(front)).fields(toward(theta, inside), [6.0])[:, 0, :2]
    for name, mesh in drawn.items():
        found = MeshBody(MeshShape(mesh)).fields(toward(theta, inside), [6.0])[:, 0, :2]
        off = [level(found[:, n]) - level(good[:, n]) for n in (0, 1)]
        judge(f"sheets, {name}", max(map(abs, off)) < 0.5, f"VV {off[0]:+.1f} dB, HH {off[1]:+.1f} dB against plates drawn on one side "
              f"({level(good[:, 0]):.1f}/{level(good[:, 1]):.1f} dBsm)")
    both = np.concatenate([front, back])
    whole = np.concatenate([both, *cross, *(turned(part) for part in cross)])
    row = [MeshBody(MeshShape(whole)).fields(toward(theta, inside + quarter), [6.0])[:, 0, :2] for quarter in (0, 90, 180, 270)]
    off = [level(x[:, 0]) - level(good[:, 0]) for x in row]
    judge("sheets, a cross of four sheets seen into its four corners", max(map(abs, off)) < 0.7,
          "VV " + ", ".join(f"{x:+.1f}" for x in off) + " dB against the single corner")


def ridge():
    """A corner of flat faces, one of them with a shallow ridge along its middle: how it is cut into triangles must not matter."""
    size, looks = 0.4, toward(90.0, np.arange(10.0, 81.0, 5.0))
    for turn in (8.0, 20.0):
        half, slope = size / 2, np.radians(turn)
        faces = lambda count: np.concatenate([
            plate((0, 0, -.2), (0, 0, .4), (half, 0, 0), count),
            plate((half, 0, -.2), (0, 0, .4), (half * np.cos(slope), -half * np.sin(slope), 0), count),
            plate((0, 0, -.2), (0, size, 0), (0, 0, .4), count)])
        fields = {count: MeshBody(MeshShape(faces(count))).fields(looks, [10.0])[:, 0, :2] for count in (1, 4, 16)}
        off = {count: [level(fields[count][:, n]) - level(fields[16][:, n]) for n in (0, 1)] for count in (1, 4)}
        judge(f"ridge of {turn:g} degrees", max(map(abs, off[1])) < 1.0, ", ".join(
            f"{2 * count ** 2} triangles a face {a:+.1f}/{b:+.1f} dB" for count, (a, b) in off.items()) + " against 512 a face (VV/HH)")


def swept(around, along, span=5.0, chord=2.0, sweep=35.0, thick=0.08, start=0.5):
    turn = np.linspace(0, 2 * np.pi, around + 1)
    turn[-1] = 0
    axis, up = chord / 2 * np.cos(turn), chord * thick * np.sin(turn) * np.sqrt(0.5 * (1.0001 - np.cos(turn)))
    rib = np.array([np.column_stack([np.full_like(axis, start + span * s), up * (1 - .6 * s), axis * (1 - .6 * s) - span * s * np.tan(np.radians(sweep))])
                    for s in np.linspace(0, 1, along + 1)])
    a, b, c, d = rib[:-1, :-1], rib[1:, :-1], rib[1:, 1:], rib[:-1, 1:]
    caps = [[ring[:-1].mean(0), ring[i], ring[(i + 1) % around]][::flip] for ring, flip in ((rib[0], 1), (rib[-1], -1)) for i in range(around)]
    return np.concatenate([np.stack([a, b, c], 2).reshape(-1, 3, 3), np.stack([a, c, d], 2).reshape(-1, 3, 3), np.array(caps)])


def aircraft(around, along):
    z = np.linspace(-7, 7, 41)
    r = 0.8 * np.sqrt(np.clip(1 - (np.clip(z - 2, 0, None) / 5) ** 2, 0, 1)) * np.where(z < -3, 1 + (z + 3) / 4 * 0.7, 1)
    body = round_mesh([(0.0, 7.0)] + [(a, b) for a, b in zip(r[::-1], z[::-1]) if a > 1e-9 and b < 7] + [(0.0, -7.0)], 60)
    wing = swept(around, along)
    return np.concatenate([body, wing, wing * [-1, -1, 1]])


def thin():
    rng = np.random.default_rng(4)
    looks = toward(np.degrees(np.arccos(rng.uniform(-1, 1, 6))), rng.uniform(0, 360, 6))
    for around in (60, 160):
        row = []
        for along in (1, around // 5):
            shape = MeshShape(aircraft(around, along))
            start = time.process_time()
            body = MeshBody(shape)
            ready = time.process_time()
            field = body.fields(looks, [3.0], workers=1)[:, 0, :2]
            row.append((len(shape.triangles), ready - start, (time.process_time() - ready) / len(looks), field))
        one = MeshBody(MeshShape(aircraft(around, 1)), bounces=1)
        start = time.process_time()
        one.fields(looks, [3.0], workers=1)
        single = (time.process_time() - start) / len(looks)
        slower = row[0][2] / row[1][2]
        judge(f"thin, {around} facets around each wing", slower < 3 and row[0][1] < 5,
              f"one strip ({row[0][0]} triangles): {row[0][1]:.1f} s to prepare, {row[0][2]:.2f} s for a look, {single:.2f} s with one bounce; "
              f"short triangles ({row[1][0]}): {row[1][1]:.1f} s and {row[1][2]:.2f} s. {slower:.1f} times as slow; 360 looks on 4 cores "
              f"{row[0][2] * 90:.0f} s against {row[1][2] * 90:.0f} s. Mean VV {level(row[0][3][:, 0]):.1f} and {level(row[1][3][:, 0]):.1f} dBsm")


def cancel():
    from ghost_backend.assembly.mesh_estimate import estimate_body_from_mesh
    from ghost_backend.geometry.frames import CAD2AXIS
    from tests.test_assembly_features import write_stl
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "wing.stl"
        write_stl(str(file), aircraft(160, 1) @ CAD2AXIS)
        seen = []

        def report(done, total, text):
            if text.startswith("Finding"):
                seen.append(time.time())
        pressed = lambda: bool(seen) and time.time() - seen[0] > 1.0
        try:
            estimate_body_from_mesh(str(file), units="meters", output_grim=str(Path(folder) / "o.grim"), frequencies_ghz=(3.0,),
                                    azimuths_deg=tuple(np.arange(0., 360.)), elevations_deg=(0.,), cancel_check=pressed, progress_callback=report)
            text = "it finished"
        except InterruptedError:
            text = "it stopped"
        late = time.time() - seen[0] - 1.0
    judge("cancel", late < 3.0, f"pressed 1 s after the search for hiding parts began: {text} {late:.1f} s later")


def ducts():
    wave, aspects = C0 / 6e9, np.arange(105., 171., 5.)
    for width, ratio in ((2.4, 1.0), (2.4, 2.5)):
        r, t, depth = width * wave / 2, 0.12 * wave, ratio * width * wave
        profile = [(0, 2.8 * wave), (r + t, 2 * wave), (r + t, -depth), (r, -depth), (r, 0), (0, 0)]
        truth = exact(profile, 6.0, aspects)
        shape = MeshShape(round_mesh(profile, 60))
        row = {n: MeshBody(shape, bounces=n).fields(toward(aspects, 2.0), [6.0])[:, 0, :2] for n in (1, 6, 30)}
        for name, use in (("45 to 75 degrees off its axis", aspects <= 135), ("10 to 45 degrees off its axis", aspects >= 135)):
            off = {n: [level(x[use, c]) - level(truth[use, c]) for c in (0, 1)] for n, x in row.items()}
            judge(f"duct {width} wavelengths wide, {ratio:g} widths deep, {name}", min(off[6]) > -5,
                  f"exact {level(truth[use, 0]):.1f}/{level(truth[use, 1]):.1f} dBsm; " + ", ".join(
                      f"{n} bounce{'s' if n > 1 else ''} {a:+.1f}/{b:+.1f}" for n, (a, b) in off.items()) + " dB (VV/HH)")


if __name__ == "__main__":
    cases = dict(dish=dish, sheets=sheets, ridge=ridge, cancel=cancel, ducts=ducts, thin=thin)
    for name in (sys.argv[2].split(",") if len(sys.argv) > 2 else cases):
        begun = time.time()
        cases[name]()
        print(f"      ({name}: {time.time() - begun:.0f} s)", flush=True)
    print("ALL RIGHT" if not BAD else f"{len(BAD)} TO LOOK AT")
    sys.stdout.flush()
    os._exit(1 if BAD else 0)
