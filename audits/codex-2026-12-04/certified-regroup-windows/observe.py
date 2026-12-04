"""Run Claude's cert.py unchanged. Record only hashes of solver-qualified meshes."""
from pathlib import Path
import hashlib
import json
import runpy
import sys
import numpy as np

harness, product, *args = sys.argv[1:]
out = Path(args[2])
sys.path.insert(0, str(Path(product) / "tools/GHOST"))
from ghost_backend.twod import solver

qualify = solver._qualify_panel_lengths

def observed(mesh, infos, notices):
    result = qualify(mesh, infos, notices)
    # Coordinate, primitive order, and connectivity bytes; no retained mesh or numeric array.
    digest = hashlib.sha256()
    for node in mesh.nodes:
        digest.update(np.asarray(node.xy, dtype="<f8").tobytes())
    for elem in mesh.elements:
        digest.update(np.asarray(elem.node_ids, dtype="<i8").tobytes())
        digest.update(str(elem.primitive_key).encode("utf-8") + b"\0")
    with out.with_suffix(".mesh.jsonl").open("a") as stream:
        print(json.dumps(dict(nodes=len(mesh.nodes), panels=len(mesh.elements), sha256=digest.hexdigest())), file=stream)
    return result

solver._qualify_panel_lengths = observed
sys.argv = [harness, product, *args]
runpy.run_path(harness, run_name="__main__")
