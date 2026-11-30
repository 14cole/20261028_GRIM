import argparse
import json
import os
import resource
import sys
import time
from pathlib import Path

start=time.perf_counter()
cpu=time.process_time()
p=argparse.ArgumentParser()
p.add_argument('main',type=Path)
p.add_argument('case',choices=['airfoil','held'])
p.add_argument('rows',type=int)
p.add_argument('out',type=Path)
p.add_argument('--trace',action='store_true')
p.add_argument('--angles',type=int,default=180)
args=p.parse_args()
root=Path(__file__).resolve().parent
sys.path.insert(0,str(args.main.resolve()/'tools/GHOST'))
import numpy as np
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod import polynomial_quadrature as q
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
assert q._MOMENT_GEMM_ROWS==64
q._MOMENT_GEMM_ROWS=args.rows
shape_counts={}
moment_cpu=0
if args.trace:
    orig=q._monomial_moments
    def measured(kernels,*others):
        global moment_cpu
        before=time.process_time()
        result=orig(kernels,*others)
        moment_cpu+=time.process_time()-before
        shape=f'{len(kernels)}x{kernels[0].shape[0]}x{kernels[0].shape[1]}'
        shape_counts[shape]=shape_counts.get(shape,0)+1
        return result
    q._monomial_moments=measured
geo=root/(args.case+'.geo')
snapshot=build_geometry_snapshot(*parse_geometry(geo.read_text(encoding='utf-8-sig')))
if args.case=='airfoil':
    freq,degree,units,coarsen=2.,2,'inches',8.
else:
    freq,degree,units,coarsen=4.347601665727379,3,'meters',2.
snapshot['_2d_hp_coarsening']=coarsen
snapshot['_2d_hp_refinements']={}
options=dict(basis_order=degree,mesh_strategy='global',mesh_grading=False,
    factorization='compressed',assembly_threads=1,blas_threads=1,rhs_compression='auto')
angles=np.arange(args.angles)*360./args.angles
with cpu_allocation_scope(1):
    result=solve_monostatic_rcs_2d(snapshot,[freq],angles.tolist(),geometry_units=units,
        strict_quality_gate=True,compute_condition_number=True,execution_options=options)
fields={}
for pol,label in [('TE','VV'),('TM','HH')]:
    samples=result['co_solved_samples'][label]
    fields[pol]=np.asarray([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in samples])
    assert fields[pol].shape==angles.shape and np.isfinite(fields[pol]).all()
np.savez_compressed(str(args.out)+'.npz',angles=angles,**fields)
metadata=result['metadata']
selected=['linear_backend','panel_count','dense_largest_system','residual_norm_max','condition_est_max','quality_gate']
rec={key:metadata.get(key) for key in selected}
rec.update(affinity=sorted(os.sched_getaffinity(0)),GHz=freq,order=degree,rows=args.rows,cpu_s=time.process_time()-cpu,
    wall_s=time.perf_counter()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,case=args.case)
if args.trace:
    rec.update(shape_counts=shape_counts,moment_cpu_s=moment_cpu)
Path(str(args.out)+'.json').write_text(json.dumps(rec,indent=2,default=str)+'\n')
print(args.case,args.rows,rec['wall_s'],rec['cpu_s'],rec['dense_largest_system'],flush=True)
