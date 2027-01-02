"""measure.py CHECKOUT CASE [save=FILE.npz] [against=FILE.npz] [cores=N]: one run of Full Wave, with what it costs and how right it is

It solves the way the Full Wave tab does: ``solved_fields`` of the version of GRIM in CHECKOUT, in a process of its own, with the
triangles and the threads that it chooses. It prints

* the unknowns, the time, the time of the processors and the most memory that all processes of the run held together,
* how far the field is from the right one (answers/, what it is stands in README.md),
* with against= how far it is from a field saved before with save=, for example that of the version before a change.

cores=N leaves only N cores to the run (Linux and Windows). Every other program should be closed. Take the middle of three runs.

CASE is one of these, or "list". The looks: "724" are elevations 0, 10, 20 and 30 with 181 azimuths each, from the nose to the tail.
"""
import os
import sys
import threading
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DRAWN = os.path.join(HERE, "..", "accuracy_goal", "drawings")
DIELECTRIC = {5: 12 + 123j}                                             # ohm, GRIM's examples of a dielectric and a magnetic coating
MAGNETIC = {3: 59 + 169j, 6: 220.36581203721931 + 262.09166793510531j}
SWEEP = tuple(np.round(np.linspace(1.0, 3.0, 41), 3).tolist())
# name: (body, frequencies in GHz, impedance of the skin in ohm, looks, right field, what it is for)
CASES = {
    "rocket_1": ("codex", (1.0,), None, "724", None, "a small run: what the start, the triangles and the end cost"),
    "rocket_3": ("codex", (3.0,), None, "724", "../accuracy_goal/references/codex_3.npz", "finned rocket, bare"),
    "rocket_6": ("codex", (6.0,), None, "724", "../po_6_to_10_ghz/codex_6.npz", "the same at 6 GHz"),
    "rocket_10": ("codex_96", (10.0,), None, "724", "answers/rocket_10.npz", "the same at 10 GHz, the largest run of bare metal"),
    "canards_3": ("canards", (3.0,), None, "724", "../accuracy_goal/references/canards_3.npz", "four canards and four tail fins, bare"),
    "canards_3_magnetic": ("canards", (3.0,), MAGNETIC, "724", None, "the same, coated all over: two currents on each side"),
    "canards_6_magnetic": ("canards", (6.0,), MAGNETIC, "724", "../po_6_to_10_ghz/canards_6_coated.npz", "the same at 6 GHz, the largest coated run"),
    "round_3": ("round", (3.0,), None, "724", "answers/round_3.npz", "long round body, bare, against GHOST's exact answer"),
    "round_6": ("round", (6.0,), None, "724", "answers/round_6.npz", "the same at 6 GHz"),
    "round_10": ("round", (10.0,), None, "724", "answers/round_10.npz", "the same at 10 GHz"),
    "round_5_dielectric": ("round", (5.0,), DIELECTRIC, "724", "answers/round_5_dielectric.npz", "the same, a coating with little loss all over"),
    "round_6_magnetic": ("round", (6.0,), MAGNETIC, "724", "answers/round_6_magnetic.npz", "the same, a coating with much loss all over"),
    "canards_sweep": ("canards", SWEEP, None, "elevation 0", None, "41 frequencies from 1 to 3 GHz, 361 azimuths at elevation 0"),
    "canards_many_looks": ("canards", (3.0,), None, "many", None, "one frequency, 14,400 looks: 3,600 azimuths all around at four elevations"),
}


def level(field):
    return 20.0 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10.0 * np.log10(4.0 * np.pi)


def body(name):
    """Closed triangles in meters in the axes of the tab, the nose toward +y."""
    if name == "round":
        sys.path.insert(0, os.path.join(HERE, "..", "full_wave_long_bodies"))
        import round_body
        return round_body.triangles()
    place = os.path.join(HERE if name.endswith("_96") else DRAWN, f"cad_{name}.npy")
    return np.load(place) @ np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])


def directions(looks):
    """Toward the radar, V and H for each look as the tab has them."""
    az, el = {"724": (np.arange(90.0, -91.0, -1.0), (0.0, 10.0, 20.0, 30.0)), "elevation 0": (np.arange(0.0, 361.0), (0.0,)),
              "many": (np.arange(0.0, 360.0, 0.1), (0.0, 10.0, 20.0, 30.0))}[looks]
    a, e = (np.radians(each.ravel()) for each in np.meshgrid(az, el))
    d, h = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1), np.stack([-np.sin(a), np.cos(a), 0.0 * a], 1)
    return d, np.cross(h, d), h


def compared(name, found, right, floor=-40.0):
    """missed: more than 3 dB off where the right level is -40 dBsm or more, or -40 dBsm or more where it should lie below."""
    ours, true = level(found), level(right)
    up, off = true >= floor, np.abs(ours - true)
    missed = np.where(up, off > 3.0, ours >= floor)
    apart = np.abs(found - right)[up] / np.abs(right)[up]
    print(f"   {name}: {missed.sum()} of {missed.size} missed, {(off[up] > 3.0).sum()} of them more than 3 dB off; of those at {floor:g} dBsm or more "
          f"{100 * (off[up] <= 3).mean():.2f}% within 3 dB, {100 * (off[up] <= 1).mean():.2f}% within 1 dB, farthest {off[up].max():.3f} dB; "
          f"fields {100 * np.sqrt(np.mean(apart ** 2)):.2f}% apart", flush=True)


def main():
    checkout, case = os.path.abspath(sys.argv[1]), sys.argv[2]
    given = dict(each.partition("=")[::2] for each in sys.argv[3:])
    drawn_as, ghz, coat, looks, right, _why = CASES[case]
    sys.path[:0] = [checkout, os.path.join(checkout, "tools", "GHOST")]
    import psutil
    me = psutil.Process()
    if "cores" in given:
        me.cpu_affinity(me.cpu_affinity()[:int(given["cores"])])
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape, to_axis_frame
    drawn, frame = body(drawn_as), to_axis_frame(np.eye(3))
    coated = coat is not None
    impedance = np.array([[coat[each] for each in ghz]]) / 376.730313668 if coated else None
    shape = MeshShape(drawn @ frame, skin=np.ones(len(drawn), int) if coated else None)
    d, v, h = (each @ frame for each in directions(looks))
    most, busy, over = [0], {}, threading.Event()

    def watch():
        while not over.wait(0.1):
            total = 0
            for each in (me, *me.children(recursive=True)):
                try:
                    total += each.memory_info().rss
                    spent = each.cpu_times()
                    busy[each.pid] = spent.user + spent.system
                except psutil.Error:
                    pass
            most[0] = max(most[0], total)

    begun, before = time.time(), sum(me.cpu_times()[:2])
    watcher = threading.Thread(target=watch, daemon=True)
    watcher.start()
    found, unknowns = fw.solved_fields(shape, d, list(ghz), impedance=impedance)
    spent = time.time() - begun
    over.set()
    watcher.join()
    # from the polarizations about the axis of the mesh to V and H of the tab
    one, two = fw._pol_unit_vectors(d)
    p, q, r, s = ((a * b).sum(1)[:, None] for a in (one, two) for b in (v, h))
    vv, hh, vh = np.moveaxis(found, 2, 0)
    field = np.stack([p * p * vv + r * r * hh + 2 * p * r * vh, q * q * vv + s * s * hh + 2 * q * s * vh], 2)
    field = field[:, 0] if len(ghz) == 1 else field
    told = f"{max(unknowns):,} unknowns" + (f" at most, {len(ghz)} frequencies" if len(ghz) > 1 else "")
    print(f"{case} by {os.path.basename(checkout)}: {told}, {len(d):,} looks; {spent:.1f} s, processors {sum(busy.values()) - before:.0f} s, "
          f"at most {most[0] / 1e9:.2f} GB", flush=True)
    if right:
        compared("against the right field", field, np.load(os.path.join(HERE, right))["F"][:, :2])
    if "against" in given:
        compared(f"against {os.path.basename(given['against'])}", field, np.load(given["against"])["F"])
    if "save" in given:
        np.savez(given["save"], F=field, N=np.asarray(unknowns))


if __name__ == "__main__":
    if sys.argv[2:3] == ["list"] or len(sys.argv) < 3:
        print("\n".join(f"{name:20} {case[5]}" for name, case in CASES.items()))
    else:
        main()
