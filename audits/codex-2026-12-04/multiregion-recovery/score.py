"""Compare certified results only when both used the same final discretization."""
from pathlib import Path
import json, sys
import numpy as np
prefix,cross=map(Path,sys.argv[1:3])
def fields(p): return np.load(str(p)+'.npz',allow_pickle=False)
def summary(p): return json.loads(Path(str(p)+'.json').read_text())
a,b=map(summary,(prefix,cross))
def result(p):
    meta=summary(p)
    return {key:meta.get(key) for key in ('outcome','quality_gate','mesh_convergence_certified','polynomial_degree','panel_count','linear_node_count','condition_est_max','residual_norm_max')}
assert all(r['outcome']=='published' and r['quality_gate'] and r['mesh_convergence_certified'] for r in (a,b))
assert all(a[k]==b[k] for k in ('panel_count','linear_node_count','polynomial_degree'))
with fields(prefix) as f,fields(cross) as ref:
    scores={pol:float(np.max(abs(f[pol]-ref[pol]))/np.max(abs(ref[pol]))) for pol in ('TE','TM')}
    assert all(len(f[pol])==len(ref[pol])==180 for pol in ('TE','TM'))
print(json.dumps(dict(recovered=result(prefix),reference=result(cross),max_relative_complex_field_error=scores),indent=2))
