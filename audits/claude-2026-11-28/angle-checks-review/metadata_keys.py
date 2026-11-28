"""Recursive metadata key sets of a small mixed solve: GRIM_ROOT=<tree> python metadata_keys.py out.json"""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ["GRIM_ROOT"]); sys.path.insert(0, str(ROOT / "tools" / "GHOST"))
import fixture
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
import ghost_backend.twod.solver as solver
parsed = parse_geometry(fixture.text(48, 32, 2))
snap = build_geometry_snapshot(*parsed)
keys = {}
for backend in ("dense", "compressed"):
    r = solver.solve_monostatic_rcs_2d(snap, [fixture.GHZ], [0.0, 30.0, 60.0, 90.0], geometry_units="meters",
        strict_quality_gate=True, execution_options=dict(factorization=backend, mesh_strategy="global", basis_order=1))
    found = set()
    def walk(o, path=""):
        if isinstance(o, dict):
            for k, v in o.items():
                found.add(path + "/" + str(k)); walk(v, path + "/" + str(k))
        elif isinstance(o, list) and o:
            walk(o[0], path + "[]")
    walk(r["metadata"])
    keys[backend] = sorted(found)
    keys[backend + "_top_level_result"] = sorted(r)
json.dump(keys, open(sys.argv[1], "w"), indent=1)
