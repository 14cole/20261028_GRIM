"""Measure geometry and native libraries in the independent Dense process without retaining arrays."""
import hashlib, json, runpy, sys
from pathlib import Path
from functools import wraps
import numpy as np
driver, tree, geo, freq, prefix,*extra = sys.argv[1:]
sys.path.insert(0, str(Path(tree).resolve()/'tools/GHOST'))
from ghost_backend.twod import solver
from ghost_backend.twod.formulations import regions
from ghost_backend.twod.assembly.native import __file__ as native_module
path=Path(prefix+'.reference-trace.jsonl')
def put(x):
    with path.open('a') as f: f.write(json.dumps(x)+'\n')
old=solver._qualify_panel_lengths
@wraps(old)
def qualification(mesh,infos,notices):
    value=old(mesh,infos,notices)
    h=hashlib.sha256()
    for node in mesh.nodes: h.update(np.asarray(node.xy,dtype='<f8').tobytes())
    for elem in mesh.elements:
        h.update(np.asarray(elem.node_ids,dtype='<i8').tobytes())
        h.update(str(elem.primitive_key).encode()+b'\0')
    put(dict(event='mesh',panels=len(mesh.elements),nodes=len(mesh.nodes),digest=h.hexdigest()))
    return value
solver._qualify_panel_lengths=qualification
sys.argv=[driver,tree,geo,freq,prefix,*extra]
try: runpy.run_path(driver,run_name='__main__')
finally:
    paths={r.split()[-1] for r in Path('/proc/self/maps').read_text().splitlines() if any(t in r for t in ('libghost_','libscipy_openblas','libopenblas'))}
    put(dict(event='native',paths=sorted(paths)))
