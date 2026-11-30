"""Take the actual first Automatic mesh before assembly. This preflight performs no solve."""
import argparse,json,sys,time,resource
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('geo',type=Path);p.add_argument('out',type=Path);p.add_argument('--freq',type=float,default=15);a=p.parse_args()
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod import solver
from ghost_backend.twod.adaptive_geometry import protected_vertices
class Ready(BaseException): pass
s=build_geometry_snapshot(*parse_geometry(a.geo.read_text()));protected=protected_vertices(s,1);build=solver._build_panels
result={};ts=time.perf_counter()
def capture(*args,**kw):
    panels=build(*args,**kw)
    rays={}
    for panel in panels:
        for x,y in [(panel.p0,panel.p1),(panel.p1,panel.p0)]:
            if protected.at(x):
                vec=np.asarray(y)-x; h=np.linalg.norm(vec)
                name=panel.name+'|'+' '.join('%.8f'%v for v in x)+'|'+' '.join('%.6f'%(0. if abs(v)<.5e-6 else v) for v in vec/h)
                assert name not in rays
                rays[name]=float(h)
    result.update(panels=len(panels),rays=rays);raise Ready()
solver._build_panels=capture
try:
    with cpu_allocation_scope(1):
        solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=s,frequencies_ghz=[a.freq],elevations_deg=np.arange(0,360,2).tolist(),geometry_units='meters',execution_options=dict(automatic_run('monostatic')['execution_options'],assembly_threads=1,blas_threads=1))
except Ready:pass
assert len(result['rays'])>0
result.update(wall=time.perf_counter()-ts,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(result,indent=2))
