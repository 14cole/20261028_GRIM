"""Rebuild request and exact-mesh forecasts without allocating field operators."""
import os
import argparse
import json
from pathlib import Path
import sys
p=argparse.ArgumentParser()
p.add_argument('root',type=Path)
p.add_argument('geometry',type=Path)
p.add_argument('--budget',type=float,default=6)
p.add_argument('--ghz',type=float,default=500)
p.add_argument('--out',type=Path)
a=p.parse_args()
sys.path.insert(0,str(a.root/'tools/GHOST'))
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.selection import select_backend
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
snapshot=build_geometry_snapshot(*parse_geometry(a.geometry.read_text()))
options=opt.validate_options(dict(opt.EFFICIENT_DEFAULTS,factorization='automatic',ram_budget_gib=a.budget,assembly_threads=4,dense_residual_storage=os.environ['DENSE_STORAGE']))
args=dict(geometry_snapshot=snapshot, frequencies_ghz=[a.ghz],elevations_deg=list(range(0,360,2)), geometry_units='meters')
def run(snapshot,degree):
    xs=options if not degree else dict(options,mesh_strategy='local',basis_order=degree)
    try:
        f=select_backend(dict(args,geometry_snapshot=snapshot),xs,certified=not degree)
    except MemoryError as error:
        return dict(refused=str(error))
    rows=[]
    for row in f['meshes']:
        d=row['backend_memory_plans']['dense']
        rows.append(dict(pol=row['polarization'],phase=row['phase'],degree=row['polynomial_degree'],unknowns=row['unknowns'],
                         peaks=row['backend_peak_gib'],storage=d.get('residual_storage'),temporary_disk_bytes=d.get('temporary_disk_bytes'),
                         model=d.get('model'),dense_plan=d))
    return dict(selected=f['selected'],retry_order=f['retry_order'],candidates=f['candidates'],ranking=f['ranking'],rows=rows,budget=f['admission_budget_gib'])
with opt.cpu_allocation_scope(4),opt.execution_scope(options,limit_blas=True),linear_precision('double'),compact_samples():
    snapresults={'request':run(snapshot,0)}
    for c in (8.,4.):
        snap=dict(snapshot,_2d_hp_coarsening=c,_2d_hp_refinements={})
        for d in (2,3):
            snapresults[f'coarsening{int(c)}_p{d}']=run(snap,d)
if a.out: a.out.write_text(json.dumps(snapresults,indent=2))
for label,f in snapresults.items():
    if 'refused' in f:
        print(label, f);continue
    print(label,f['selected'],f['retry_order'],f['ranking'],[(row['degree'],row['pol'],row['unknowns'],row['peaks'],row['storage']) for row in f['rows']])
