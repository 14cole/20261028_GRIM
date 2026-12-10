"""Check untargeted multi-frequency Dense routes against the unmodified main tree."""
from argparse import ArgumentParser
from pathlib import Path
import sys,os
os.environ['OPENBLAS_NUM_THREADS']=os.environ['OMP_NUM_THREADS']='1'
import numpy as np
p=ArgumentParser();p.add_argument('tree',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
sys.path.insert(0,str(a.tree.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey,solve_bistatic_rcs_2d_survey
from ghost_backend.execution.fresh_sweep import run_fresh
src=a.tree/'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
snap,base=load_geometry_snapshot(str(src.resolve()),{})
snap['segments'][0]['properties'][1]='5'
common=dict(geometry_snapshot=snap,material_base_dir=base,geometry_units='meters',frequencies_ghz=[.22,.25,.23])
out={}
for mode,solve,axes in [('monostatic',solve_monostatic_rcs_2d_survey,dict(elevations_deg=[-52.,104.,22.])),('bistatic',solve_bistatic_rcs_2d_survey,dict(incidence_angles_deg=[-11.,62.,0.],observation_angles_deg=[70.,42.,-5.,17.,0.]))]:
    args=dict(common,**axes)
    cfg=dict(automatic_run(mode,ram_budget_gib=2.)['execution_options'],factorization='dense',basis_order=1,mesh_strategy='global',assembly_threads=1,blas_threads=1)
    for path in ('direct','fresh'):
        result=solve(**args,execution_options=cfg) if path=='direct' else run_fresh(solve,args,cfg,'double',False,frequency_workers=1)
        for pol,rows in result['co_solved_samples'].items():
            out['_'.join((mode,path,pol))]=np.array([(r['frequency_ghz'],r['theta_inc_deg'],r['theta_scat_deg'],r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows])
np.savez(a.output,**out)
