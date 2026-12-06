"""Unmodified single-polarization entry on the exact cubic mesh used for certification."""
from pathlib import Path
import argparse
import json
import sys
import time
p=argparse.ArgumentParser()
p.add_argument('root'); p.add_argument('geo'); p.add_argument('frequency',type=float);p.add_argument('out')
p.add_argument('--budget',required=True,type=float);p.add_argument('--mode',default='compressed')
args=p.parse_args()
sys.path.insert(0,str(Path(args.root).resolve()/'tools/GHOST'))
import numpy as np
from ghost_backend.execution import options as opt
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod import solver
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
snapshot=build_geometry_snapshot(*parse_geometry(Path(args.geo).read_text()))
snapshot.update(_2d_hp_coarsening=8.,_2d_hp_refinements={})
options=opt.validate_options(dict(opt.EFFICIENT_DEFAULTS,factorization=args.mode,ram_budget_gib=args.budget,assembly_threads=4,basis_order=3,mesh_strategy='local'))
kw=dict(geometry_snapshot=snapshot,frequencies_ghz=[args.frequency],elevations_deg=list(range(0,360,2)),geometry_units='meters',polarization='TE',compute_condition_number=True,strict_quality_gate=True,solver_method='experimental_cpu')
t=time.monotonic()
with opt.cpu_allocation_scope(4),opt.execution_scope(options,limit_blas=True),linear_precision('double'),compact_samples():
    result=solver.solve_monostatic_rcs_2d_single_polarization(**kw)
m=result['metadata']
fields=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in result['samples']])
np.savez(args.out+'.npz',TE=fields)
Path(args.out+'.json').write_text(json.dumps({**{k:m.get(k) for k in ('condition_est_max','residual_norm_max','quality_gate','panel_count','linear_node_count','solver_method')},'wall_seconds':time.monotonic()-t},default=str))
