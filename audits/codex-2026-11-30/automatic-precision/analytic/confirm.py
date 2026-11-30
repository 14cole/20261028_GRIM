"""Replay the public decision, then compare P2 and P3 on exactly its published panels."""
import argparse
import copy
import hashlib
import json
import resource
import sys
import time
from pathlib import Path
from unittest.mock import patch

import numpy as np
from common import ANG, GHz, HERE, fields

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('checkout', type=Path)
parser.add_argument('input_json',type=Path)
args=parser.parse_args()
sys.path.insert(0,str(args.checkout.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod import solver

src=args.input_json
job=json.loads(src.read_text()); prior=np.load(src.with_suffix('.npz'))
out=HERE/'confirmation';out.mkdir(exist_ok=True)
stem=out/src.stem
route=automatic_run('monostatic');opts=dict(route['execution_options'],assembly_threads=1,blas_threads=1)
baseline=build_geometry_snapshot(*parse_geometry(src.with_suffix('.geo').read_text()))
kw=dict(geometry_snapshot=baseline,frequencies_ghz=[GHz],elevations_deg=ANG.tolist(),geometry_units='meters')
orig=solver.solve_monostatic_rcs_2d;build=solver._build_panels
state={}; log={}; data={'angles':ANG}; tstart=time.perf_counter()

def record_panels(*args,**kwargs):
    panels=build(*args,**kwargs);state['panels']=panels;return panels

def traced(*args,**kwargs):
    state['snapshot']=copy.deepcopy(kwargs['geometry_snapshot'])
    with patch.object(solver,'_build_panels',record_panels):
        return orig(*args,**kwargs)

with cpu_allocation_scope(1):
    with patch.object(solver,'solve_monostatic_rcs_2d',traced):
        res=solver.solve_monostatic_rcs_2d_certified(**kw,execution_options=opts,mesh_convergence_policy=job['policy'],solver_method=route['solver_method'])
    assert res['metadata']['mesh_convergence_certified']
    panel_array=np.asarray([(x.p0,x.p1) for x in state['panels']]); data['panel_endpoints']=panel_array
    md=res['metadata']; log['base_replay_s']=time.perf_counter()-tstart
    log['public_degree']=md['polynomial_degree'];log['panels']=md['panel_count']; log['coarse_panel_count']=job['history'][0]['panels'];assert len(panel_array)==md['panel_count'];assert md['polynomial_degree']==1
    log['coordinates_sha256']=hashlib.sha256(panel_array.tobytes()).hexdigest()
    for pol,z in fields(res).items():
        assert np.array_equal(z,prior[pol]);data['p1_'+pol]=z
    for degree in (2,3):
        calls=[]
        def same_panels(*a,**k):calls.append(1);return state['panels']
        before=time.perf_counter()
        with patch.object(solver,'_build_panels',same_panels):
            enriched=orig(**dict(kw,geometry_snapshot=state['snapshot']),execution_options=dict(opts,mesh_strategy='global',factorization='dense',basis_order=degree),strict_quality_gate=True,compute_condition_number=True)
        em=enriched['metadata']; assert calls and em['polynomial_degree']==degree and em['panel_count']==md['panel_count'] and em['quality_gate']['passed']
        log[f'p{degree}_seconds']=time.perf_counter()-before
        log[f'p{degree}_n']=em['dense_largest_system']
        for pol,z in fields(enriched).items(): data[f'p{degree}_{pol}']=z
log.update(peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,whole_s=time.perf_counter()-tstart)
stem.with_suffix('.json').write_text(json.dumps(log,indent=2)+'\n');np.savez_compressed(stem.with_suffix('.npz'),**data)
print(stem.name,log,flush=True)
