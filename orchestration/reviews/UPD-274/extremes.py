"""extremes.py CHECKOUT KIT [parts=plain;low;fine;units] [plain=FOLDER]: "Full wave" at its limits.

plain: the compiled code for processors without AVX2 (a library whose far_of_this_machine always returns far_plain, in
       FOLDER/native) against the usual one: time and difference of the fields.
low:   the ball of 0.1 m from 1 to 300 MHz against the exact series, in single precision.
fine:  the ball drawn with 327,680 triangles: time of every step, and the result.
units: the can in inches, feet and millimeters, and with turned normals: the same result?
"""
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../../checks/full_wave")]
from known import db, option, solved                    # reads the arguments, too


def main():
    import numpy as np
    from bodies import CAN, SPINDLE, ball_field, ball_mesh, looks_of, turned, write_stl
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, to_axis_frame
    parts, folder = option.get("parts", "plain;low;fine;units").split(";"), tempfile.mkdtemp()
    file = os.path.join(folder, "x.stl")
    if "plain" in parts:
        shape = MeshShape(to_axis_frame(turned(SPINDLE)))
        looks = looks_of(np.arange(-90.0, 91.0, 2.0), np.full(91, 10.0))[0]
        skin = fw.even(fw.skin_of(shape), fw.Size.of(shape).side(1.5))
        found, usual = {}, fw.__file__
        for name, place in (("usual", usual), ("plain", os.path.join(option["plain"], "x.py")), ("usual", usual), ("plain", os.path.join(option["plain"], "x.py"))):
            fw._library.cache_clear()
            fw.__file__ = place
            system = fw.System(skin, 1.5, fw.threads_here())
            begun = time.time()
            system.fill()
            took = time.time() - begun
            matrix = system.matrix.copy() if name not in found else None
            system.factor()
            found.setdefault(name, (system.fields(looks), matrix))
            print(f"{name}: {fw._library()._name[-60:]}: {system.size:,} unknowns, matrix in {took:.1f} s", flush=True)
        fw.__file__ = usual
        fw._library.cache_clear()
        (a, one), (b, two) = found["usual"], found["plain"]
        print(f"   largest difference: of the matrix {np.abs(one - two).max() / np.abs(one).max():.1e} of its largest number, of the fields "
              f"{np.abs(a - b).max() / np.abs(a).max():.1e} of the peak, {np.abs(db(a[:, :2]) - db(b[:, :2])).max():.4f} dB", flush=True)
    if "low" in parts:
        write_stl(file, ball_mesh(0.1, 4))
        ghz = np.array([0.001, 0.003, 0.01, 0.03, 0.1, 0.3])
        field, record, _made = solved(file, ghz, [0.0, 40.0], [0.0, 30.0])
        for f, each in enumerate(ghz):
            exact = ball_field(0.1, each)
            off = field[:, :, f, :2] / exact
            print(f"ball at {1e3 * each:g} MHz ({db(exact):.1f} dBsm): {np.abs(20 * np.log10(np.abs(off))).max():.3f} dB, phase up to {np.abs(np.degrees(np.angle(off))).max():.2f} deg off", flush=True)
    if "fine" in parts:
        mesh = ball_mesh(0.1, 7)
        write_stl(file, mesh)
        begun = time.time()
        shape = MeshShape(to_axis_frame(mesh))
        steps = [f"shape {time.time() - begun:.1f} s"]
        begun = time.time()
        skin = fw.skin_of(shape)
        steps.append(f"skin {time.time() - begun:.1f} s")
        begun = time.time()
        even = fw.even(skin, fw.Size.of(shape).side(1.5))
        steps.append(f"even triangles {time.time() - begun:.1f} s ({len(even.faces):,} of {len(mesh):,})")
        begun = time.time()
        field, record, _made = solved(file, [1.5], np.arange(0.0, 360.0, 15.0), [0.0, 30.0])
        off = field[..., 0, :2] / ball_field(0.1, 1.5)
        print(f"fine ball: {', '.join(steps)}; the whole run {time.time() - begun:.1f} s, {record['unknowns']:,} unknowns, "
              f"{np.abs(20 * np.log10(np.abs(off))).max():.3f} dB, phase up to {np.abs(np.degrees(np.angle(off))).max():.2f} deg off", flush=True)
    if "units" in parts:
        can, first = turned(CAN, 36), None
        for units, scale, more in (("m", 1.0, {}), ("in", 1 / 0.0254, {}), ("ft", 1 / 0.3048, {}), ("mm", 1000.0, {}), ("m", 1.0, dict(flip_normals=True))):
            write_stl(file, can * scale)
            field, record, made = solved(file, [1.5], np.arange(-90.0, 91.0, 5.0), [0.0, 20.0], units=units, **more)
            first = field if first is None else first
            print(f"can in {units} {more or ''}: {record['unknowns']:,} unknowns, up to {np.abs(db(field[..., :2]) - db(first[..., :2])).max():.3f} dB from the one in meters, warnings {made['warnings']}", flush=True)


if __name__ == "__main__":
    main()
