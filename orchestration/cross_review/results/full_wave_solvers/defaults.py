"""defaults.py CODEX_FOLDER MESH.npy GHZ pec|all [memory_gb] [scratch=1] [name=value …]: what Codex's solver plans for 724 looks when a user sets only the memory."""
import json, os, sys, time
os.environ["OPENBLAS_NUM_THREADS"] = "1"
tree, mesh, ghz, skin, gb, *more = sys.argv[1:]
sys.path.insert(0, tree)
import numpy as np
import fullwave.solver as s
s._memory_budget = lambda options: int(options.memory_gb * 1e9)         # as if this computer had that much free
o = {k: json.loads(v) if v[0] in "0123456789.tf" else v for k, v in (x.split("=") for x in more)}
spec = {} if skin == "pec" else dict(blocks={"*": dict(plus="air", minus="pec", impedance=[1.4, 65.])})
try:
    d = s.solve(np.load(mesh), [float(ghz)], np.arange(-90., 91.), np.arange(0., 31., 10.), options=dict(memory_gb=float(gb), **o), plan=True, progress=None, **spec)[0]
    print(f"{ghz} GHz {skin} {' '.join(more)}: {d['algorithm']}, {d['dof']:,} currents, {d['sectors']} sectors, {d['estimated_bytes'] / 1e9:.1f} GB, disk {d.get('estimated_disk_bytes', 0) / 1e9:.1f} GB, {d['estimated_seconds']:,.0f} s; "
          + " / ".join(a[:90] for a in d["alerts"]), flush=True)
except (ValueError, MemoryError) as x:
    print(f"{ghz} GHz {skin} {' '.join(more)}: REFUSED {x}", flush=True)
