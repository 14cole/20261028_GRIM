"""tip.py CODEX_FOLDER GHZ NOSE SIDES OPTIONS_JSON: a body with one mirror plane and a pointed nose, mesh stage of Codex's solver.
NOSE: ogive (0.46 m, tangent), cone (0.3 m), blunt (the ogive cut flat at 4 mm radius)."""
import json, os, sys
os.environ["OPENBLAS_NUM_THREADS"] = "1"
tree, ghz, nose, n, o = sys.argv[1:]
import pathlib, runpy
here = str(pathlib.Path(__file__).parent)
sys.argv = ["x", ".", ".", "none"]
m = runpy.run_path(here + "/long_round.py", run_name="m")
line = m["outline"]("pointed")
if nose == "cone":
    line = [(0, 1.0668), (.0762, .7668)] + line[-3:]
if nose == "blunt":
    line = [(0, 1.0548), (.004, 1.0548)] + [p for p in line[1:] if p[0] > .004 or p[1] < 1.0]
sys.path.insert(0, tree)
from fullwave import solve
try:
    d = solve(m["triangles"](line, int(n)), [float(ghz)], [0.], [0.], plan=True, progress=None, options=json.loads(o))[0]
    said = f"ok, {d['dof']} currents in {d['sectors']} sectors"
except ValueError as x:
    said = "REFUSED " + str(x)[:70]
print(f"{ghz} GHz {nose} {n} sides {o}: {said}", flush=True)
