"""Is the advice on azimuth steps right, and does an estimate take as long as the window says?

    steps_and_time.py CHECKOUT [steps,time]

steps: averages over 40 to 90 degrees with steps of 1, 1.5 and 2 lobes, from every first look, against steps of an eighth of a lobe,
       and how far the highest level found lies below the true one. About 20 seconds.
time:  the time that the window shows before a run, against the run itself, for bare metal and for a coating, with few and with many
       frequencies. About 3 minutes; the computer must be otherwise idle.
"""
import os
import sys
import tempfile
import time
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
sys.path[:0] = [str(root / "tools/GHOST"), str(root), str(Path(__file__).resolve().parent.parent / "UPD-045")]
import numpy as np

from ghost_backend.assembly import estimate_advice as advice
from ghost_backend.assembly.fields import radar_frame_basis
from ghost_backend.assembly.line_expansion import C0
from ghost_backend.assembly.mesh_estimate import MeshBody, MeshShape, estimate_body_from_mesh
from ghost_backend.geometry.frames import to_axis_frame
from tests.test_assembly_features import box, write_stl

wanted = sys.argv[1].split(",") if len(sys.argv) > 1 else ["steps", "time"]


def split(triangles, times):
    for _ in range(times):
        a, b, c = np.moveaxis(triangles, 1, 0)
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        triangles = np.concatenate([np.stack(t, 1) for t in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return triangles


def ellipsoid(size, times):
    corner = np.array([[1, 0, 0], [0, 1, 0], [-1, 0, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    faces = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    ball = split(np.array([corner[list(f)] for f in faces]), times)
    return ball / np.linalg.norm(ball, axis=2, keepdims=True) * size


def wing(root_y, tip_y, chord, half, thick=0.02):
    """A swept slab on both sides."""
    slab = box((1.0, 1.0, 1.0)) + [0.5, 0.0, 0.0]
    x = slab[..., 0]
    y = root_y + (tip_y - root_y) * x + chord * (1.0 - 0.6 * x) * slab[..., 1]
    right = np.stack([half * x, y, thick * slab[..., 2]], axis=-1)
    return np.concatenate([right, (right * [-1, 1, 1])[:, ::-1]])


plane = lambda times: np.concatenate([ellipsoid([0.3, 2.0, 0.3], times), split(wing(0.3, -0.9, 0.9, 1.6), max(0, times - 2)),
                                      split(wing(-1.5, -1.9, 0.5, 0.6), max(0, times - 3))])

if "steps" in wanted:
    print("Error of the average level, dB, over windows of 40 to 90 degrees and all first looks; and how much of the highest level is missed")
    for name, mesh, ghz in (("box 3 x 1 x 0.5 m", box((1.0, 3.0, 0.5)), 3.0), ("winged body, 4 m", plane(4), 3.0)):
        lobe = advice.azimuth_lobe_deg(advice.horizontal_width(mesh), [ghz])
        azimuths = np.arange(0.0, 360.0, lobe / 8.0)
        directions = radar_frame_basis(azimuths, [0.0])[0]
        body = MeshBody(MeshShape(to_axis_frame(mesh)), bounces=1)
        field = body.fields(directions, np.array([ghz]))
        level = np.abs(field.reshape(len(azimuths), -1)[:, 0]) ** 2
        for lobes in (1.0, 1.5, 2.0):
            step, worst, missed, full = int(round(8 * lobes)), 0.0, 0.0, 0.0
            for first in range(step):
                full = max(full, abs(10 * np.log10(level[first::step].mean() / level.mean())))
                missed = max(missed, 10 * np.log10(level.max() / level[first::step].max()))
            for degrees in (40, 60, 90):
                count = int(degrees / lobe * 8)
                for start in range(0, len(level) - count, max(1, count // 7)):
                    part = level[start:start + count]
                    for first in range(step):
                        worst = max(worst, abs(10 * np.log10(part[first::step].mean() / part.mean())))
            print(f"{name:20s} lobe {lobe:.3f} deg, steps of {lobes} lobes: window {worst:5.2f}, full turn {full:5.2f}, "
                  f"highest level {missed:5.2f} dB too low, {'named' if advice.is_too_coarse(step * lobe / 8.0, lobe) else 'not named'}")

if "time" in wanted:
    folder = Path(tempfile.mkdtemp())
    coating = folder / "coating.csv"
    print(f"\nTime of a run on {os.cpu_count()} processors")
    for name, mesh, elevation in (("winged body", plane(4), 0.0), ("winged body", plane(4), 15.0), ("ellipsoid", ellipsoid([0.5, 1.5, 0.5], 4), 0.0)):
        path = folder / "mesh.stl"
        write_stl(path, mesh)
        speed = advice.measured_speed(np.asarray(mesh))
        for skin in ("metal", "coated"):
            for frequencies in (np.array([3.0]), np.linspace(2.0, 4.0, 101)):
                coating.write_text("frequency_ghz,resistance_ohm,reactance_ohm\n" + "".join(f"{f},{120 + 5 * f},{90 - 4 * f}\n" for f in (1.0, 3.0, 5.0)))
                looks = 48 if skin == "metal" else 16
                begun = time.perf_counter()
                try:
                    estimate_body_from_mesh(path, units="meters", output_grim=folder / "out.grim", frequencies_ghz=frequencies,
                                            azimuths_deg=np.arange(looks) * 360.0 / looks, elevations_deg=[elevation],
                                            coating=coating if skin == "coated" else None)
                except ValueError as exc:
                    print(name, skin, exc)
                    break
                took, told = time.perf_counter() - begun, speed.seconds(looks, len(frequencies))
                print(f"{name:12s} {len(mesh):6,} triangles, elevation {elevation:2.0f}, {skin:6s} {len(frequencies):4d} frequencies, {looks} looks: "
                      f"told {told:6.1f} s, took {took:6.1f} s, {took / told:4.1f} times", flush=True)
