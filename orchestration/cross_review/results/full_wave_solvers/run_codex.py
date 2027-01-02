"""run_codex.py MESH.npy GHZ OUT.npz [impedance=1.4+65j] [like=A|B|default|fine] [name=value …]: one run of Codex's solver.

Run it in tools/FULL_WAVE of its branch. MESH.npy holds triangles in meters in the tab's axes. like=A and B are the settings
of the handoff's large runs (0.24 and 0.208 wavelengths); default leaves everything to the solver. Other names are options of
the solver. OUT.npz: F (look, [VV, HH, VH, HV]) at the elevations 0, 10, 20, 30 and the azimuths -90 to 90, and what it told.
"""
import json
import os
import sys
import threading
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
sys.path.insert(0, os.getcwd())
import numpy as np
import psutil
from fullwave import solve

mesh, ghz, out, *rest = sys.argv[1:]
given = dict(each.split("=", 1) for each in rest)
z, like = given.pop("impedance", None), given.pop("like", "default")
plan = given.pop("plan", "") == "1"
scratch = given.pop("scratch", os.path.splitext(out)[0] + "_scratch")
os.makedirs(scratch, exist_ok=True)
options = dict(threads=4, scratch_dir=scratch)
if like in "AB":
    options.update(quality="survey", pack_scratch=True, leaf_size=1280, rank_tolerance=3e-5, scratch_gb=40., align=False,
                   spacing=dict(A=.24, B=.208)[like], **(dict(algorithm="symmetric", projection_looks=181) if z else
                                                         dict(algorithm="axial", share=.01)))
elif like == "fine":
    options.update(quality="fine")
options.update({k: json.loads(v) if v[0] in '0123456789.tf[' and v != "fine" else v for k, v in given.items()})
spec = {} if z is None else dict(blocks={"*": dict(plus="air", minus="pec", impedance=[complex(z).real, complex(z).imag])})
az, el = np.arange(-90., 91.), np.arange(0., 31., 10.)
most, over = [0, 0], threading.Event()


def watch():
    me = psutil.Process()
    while not over.wait(.5):
        most[0] = max(most[0], me.memory_info().rss)
        size = 0
        for folder, _, names in os.walk(scratch):
            for n in names:
                try:
                    size += os.stat(os.path.join(folder, n)).st_blocks * 512
                except OSError:
                    pass
        most[1] = max(most[1], size)


threading.Thread(target=watch, daemon=True).start()
begun, log = time.time(), []
try:
    got = solve(np.load(mesh), [float(ghz)], az, el, options=options, plan=plan, progress=lambda s: log.append(f"{time.time() - begun:7.0f} s {s}"), **spec)
finally:
    over.set()
    open(os.path.splitext(out)[0] + ".log", "w").write("\n".join(log))
took = time.time() - begun
d = got[0] if plan else got.diagnostics[0]
keep = {k: v for k, v in d.items() if isinstance(v, (int, float, str, bool))}
keep.update(took=took, peak_gb=most[0] / 1e9, disk_gb=most[1] / 1e9, options=options, alerts=list(map(str, d.get("alerts", []))), left_behind=os.listdir(scratch))
if not plan:
    np.savez(out, F=got.field[:, :, 0].transpose(1, 0, 2).reshape(-1, 4), told=json.dumps(keep, default=str))
print(json.dumps({k: keep.get(k) for k in ("ghz", "target_m", "dof", "sectors", "algorithm", "estimated_seconds", "estimated_bytes", "estimated_disk_bytes", "took", "peak_gb", "disk_gb", "left_behind", "alerts")}, default=str))
