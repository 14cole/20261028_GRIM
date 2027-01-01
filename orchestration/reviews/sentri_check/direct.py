"""direct.py CHECKOUT QUARTER.npz GHZ OUT.npz [share=0] [single] [step=1]: the field of the test vehicle, solved on the
very triangles of its mesh, as a solver like SENTRi does that computes on the triangles it is given. It uses the
equations and the quadrature of GRIM's "Full wave" and the two mirror planes of accuracy_goal/mirrored.py, but not the
triangles that "Full wave" makes for itself, and the electric field equation alone (share=0).

OUT.npz: az (phi from +x as in SENTRi and GRIM, 90 at the nose), el (up from the horizon), F (look, [VV, HH]) in meters.
"""
import pathlib
import runpy
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
options = dict(each.split("=", 1) for each in sys.argv[5:] if "=" in each)
mirrored = runpy.run_path(str(HERE.parent / "accuracy_goal" / "mirrored.py"), run_name="mirrored")
fw = mirrored["fw"]
fw._SHARE = float(options.get("share", 0))

kit, ghz = np.load(sys.argv[2]), float(sys.argv[3])
points, faces = kit["points"].astype(float), kit["faces"].astype(np.int32)
part = fw.Skin(points, faces, np.zeros(len(faces), np.int32), np.zeros(len(faces), np.int32))
on = points[:, :2] == 0.0
begun = time.time()
system = mirrored["Mirrored"](part, on, [0.0, 0.0], ghz, int(options.get("threads", 4)))
# phi from -90 (tail) over 0 (side) to 90 (nose); the other side is the same
az, el = (each.ravel() for each in np.meshgrid(np.arange(-90.0, 90.5, float(options.get("step", 1))), [0.0, 20.0]))
looks = [each[:, [2, 0, 1]] for each in mirrored["looks_of"](az, el)]          # into the axes of the quarter
told = lambda spent: print(f"  {time.time() - begun:.0f} s", spent.round(0), flush=True)  # noqa: E731
fields, spent = system.solve(*looks, single="single" in sys.argv, told=told)
print(f"{system.own * 4:,} triangles, {system.each * 4:,} unknowns in 4 parts of {system.each:,}; "
      f"matrix {spent[0]:.0f}, solution {spent[1]:.0f}, {len(az)} looks {spent[2]:.0f} s", flush=True)
np.savez(sys.argv[4], az=az, el=el, F=fields, N=system.each * 4, ghz=ghz)
