"""Fresh specified-P1 1 GHz solve on the actual airfoil with the two local triple changes."""
import argparse, contextlib, json, resource, sys, time
from pathlib import Path
from unittest.mock import patch
import numpy as np
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('route',choices=['stock','triple']);p.add_argument('out',type=Path)
a=p.parse_args();root=a.checkout.resolve();sys.path.insert(0,str(root/'tools/GHOST'))
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope
from ghost_backend.twod import geometry as g
from ghost_backend.twod import solver as s
from ghost_backend.io.solver_export import export_solver_result
controls=json.loads(Path(__file__).with_name('result.json').read_text())['rows']
old=g._sharp_vertices
def trial(edges,*args,**kw):
    lookup=old(edges,*args,**kw)
    for v in controls:
        if v['walled']: continue
        origin=.0254*np.asarray(v['coordinates_inch'])
        ends=[e[3] for e in edges if np.linalg.norm(e[0]-origin)<1e-10 or np.linalg.norm(e[1]-origin)<1e-10]
        assert len(ends)==3
        key=lookup.welder.lookup(origin)
        lookup[key]=(min(value['exponent'][0] for value in v['pol'].values()),max(ends))
    return lookup
runtime=automatic_run('monostatic');ex=dict(runtime['execution_options'],factorization='dense',mesh_strategy='global',basis_order=1,mesh_grading=True,assembly_threads=1,blas_threads=1)
start=time.perf_counter();snap,base=load_geometry_snapshot(str(root/'airfoil.geo'),{})
with (patch.object(g,'_sharp_vertices',trial) if a.route=='triple' else contextlib.nullcontext()),cpu_allocation_scope(1):
 res=s.solve_monostatic_rcs_2d(snap,[1.],np.arange(0,360,2.).tolist(),geometry_units='inches',material_base_dir=base,solver_method=runtime['solver_method'],execution_options=ex,max_panels=100000)
export_solver_result(res,str(a.out.with_suffix('.grim')),source_path='airfoil.geo')
m=res['metadata']
a.out.with_suffix('.json').write_text(json.dumps(dict(label=a.route,wall_s=time.perf_counter()-start,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,panels=m['panel_count'],unknowns=m['dense_largest_system'],quality=m['quality_gate']['passed'],mesh=m.get('mesh_convergence_certified')),indent=2)+'\n')
