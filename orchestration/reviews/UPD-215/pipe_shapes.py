"""Looks into round openings of several shapes against GHOST's exact solution for round bodies.

    pipe_shapes.py CHECKOUT GHZ [SHAPE …] [sides=36,72] [ohm=R,X]

The same outline goes to both: a round body 0.3 m wide and 0.66 m long, open at the rear. SHAPE: pipe (0.24 m wide, 0.6 m deep), hub (with a
hub 0.12 m wide and a cone on its bottom), flare (the opening 0.24 m wide, the bottom 0.14), dome (a round bottom), step (narrower inside),
shallow (0.12 m deep). Mean error in dB (in the plane of the look / across it) and share of looks within 3 dB, 3 to 15, 18 to 30, 33 to 45 and
48 to 63 degrees off the axis. Exact results are kept in the folder KEEP.
"""
import os, sys, time
from pathlib import Path
for name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(name, "1")
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
TREE = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(TREE), str(TREE / "tools/GHOST"), str(HERE.parents[1] / "cross_review/results/second_round/scripts")]
os.chdir(os.environ.get("KEEP", "."))
import numpy as np
from po_bodies import refine_line, revolve, rot, volume, db
from GRIM_Backend.geometry.frames import to_axis_frame, CAD2AXIS
from GRIM_Backend.po.calculation import mesh_estimate as me, round_body as rb

R, A, DEEP, LONG = 0.15, 0.12, 0.6, 0.66
curve = [(A * np.cos(t), DEEP - 0.08 + 0.08 * np.sin(t)) for t in np.radians(np.arange(0, 91, 7.5))]
SHAPES = {
    "pipe": [(A, 0), (A, DEEP), (0, DEEP)],
    "hub": [(A, 0), (A, DEEP), (0.06, DEEP), (0.06, DEEP - 0.12), (0, DEEP - 0.22)],
    "flare": [(A, 0), (0.07, DEEP), (0, DEEP)],
    "dome": [(A, 0), *curve[:-1], (0, DEEP)],
    "step": [(A, 0), (A, 0.25), (0.08, 0.25), (0.08, DEEP), (0, DEEP)],
    "shallow": [(A, 0), (A, 0.12), (0, 0.12)],
}
off = np.arange(3, 64, 3.0)
PARTS = [(off >= low) & (off < high) for low, high in ((1, 16), (16, 31), (31, 46), (46, 64))]


def looks(turn):
    theta = np.radians(180 - off)
    return (np.stack([np.sin(theta), 0 * theta, np.cos(theta)], 1) @ rot((0, 0, 1), turn).T) @ CAD2AXIS.T


def level(field, part):
    return 10 * np.log10(4 * np.pi * np.mean(np.abs(field[..., part, :2]) ** 2, axis=tuple(range(field.ndim - 1))))


options = dict(text.split("=") for text in sys.argv[3:] if "=" in text)
ghz = float(sys.argv[2])
sides = [int(n) for n in options.get("sides", "36,72").split(",")]
ohm = complex(*map(float, options["ohm"].split(","))) / 376.730313668 if "ohm" in options else None
print(f"{TREE.name}, {ghz:g} GHz" + (f", skin {options['ohm']} ohm" if ohm else ""), flush=True)
for shape in [text for text in sys.argv[3:] if "=" not in text] or SHAPES:
    line = np.array([(0, LONG), (R, LONG), (R, 0), *SHAPES[shape]], float)
    kept = Path(f"{shape}_{ghz:g}_{options.get('ohm', 'bare')}.npy")
    if not kept.exists():
        begun = time.time()
        coat = {} if ohm is None else {"impedance": np.array([[0.0], [ohm]])}
        body = rb.RoundBody(np.array([1.0, 0, 0]), np.zeros(3), line, np.full(len(line) - 1, 0 if ohm is None else 1), 1.0, 0.0, 72)
        np.save(kept, rb.solved_fields(body, looks(0), np.array([ghz]), **coat)[:, 0])
        print(f"  {shape}: exact in {time.time() - begun:.0f} s", flush=True)
    exact = np.load(kept)
    print(f"  {shape}: exact " + " | ".join("{:.1f}/{:.1f}".format(*level(exact, part)) for part in PARTS) + " dBsm")
    for count in sides:
        mesh = revolve(refine_line(line, 0.05), count)
        mesh = mesh if volume(mesh) > 0 else mesh[:, ::-1]
        begun = time.time()
        body = me.MeshBody(me.MeshShape(to_axis_frame(mesh)), bounces=None)
        more = {} if ohm is None else {"impedance": np.array([[ohm]])}
        field = np.array([body.fields(looks(turn), [ghz], workers=1, **more)[:, 0] for turn in (0.7, 2.9)])
        near = np.abs(db(field[..., :2]) - db(exact[None, :, :2])) < 3
        print(f"    {count:3d} sides: " + " | ".join("{:+5.1f}/{:+5.1f} {:3.0f}%".format(*(level(field, part) - level(exact, part)), 100 * near[:, part].mean())
              for part in PARTS) + f"   {time.time() - begun:.0f} s", flush=True)
