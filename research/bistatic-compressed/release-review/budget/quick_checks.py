"""Compare direct with serial fresh on two physical frequencies and cancel at boundary."""
from pathlib import Path
from contextlib import nullcontext
import os,sys,threading,json
from argparse import ArgumentParser
p=ArgumentParser();p.add_argument('tree',type=Path);p.add_argument('output',type=Path)
a=p.parse_args()
os.environ['OPENBLAS_NUM_THREADS']=os.environ['OMP_NUM_THREADS']='1'
sys.path.insert(0,str(a.tree.resolve()/'tools/GHOST'))
import numpy as np
from ghost_backend.execution.options import automatic_run
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey as solve
geo=a.tree/'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
snap,b=load_geometry_snapshot(str(geo.resolve()),{})
snap['segments'][0]['properties'][1]='5'
cfg=dict(automatic_run('bistatic',ram_budget_gib=.85)['execution_options'],
         factorization='compressed',assembly_threads=1,blas_threads=1)
args=dict(geometry_snapshot=snap,material_base_dir=b,geometry_units='meters',frequencies_ghz=[.22,.24],
          incidence_angles_deg=[-72.,18.,100.25],observation_angles_deg=np.linspace(179.5,-178.57,429).tolist())
rec={}
for storage in ('plain','compact'):
    with compact_samples() if storage=='compact' else nullcontext():
        direct=solve(**args,execution_options=cfg)
        fresh=run_fresh(solve,args,cfg,'double',False,frequency_workers=1)
        errs={}
        for pol in ('VV','HH'):
            samples=direct['co_solved_samples'][pol]
            other=fresh['co_solved_samples'][pol]
            assert len(other)==len(samples)==2*3*429
            errors=[]
            for r,s in zip(samples,other):
                assert (r['frequency_ghz'],r['theta_inc_deg'],r['theta_scat_deg'])==(s['frequency_ghz'],s['theta_inc_deg'],s['theta_scat_deg'])
                errors.append(abs(complex(r['rcs_amp_real']-s['rcs_amp_real'],r['rcs_amp_imag']-s['rcs_amp_imag'])))
            errs[pol]=max(errors)
            assert errs[pol] < 1e-12
        rec[storage]=errs
stop=threading.Event()
def cb(done,total,msg):
    if done==1000 and total==2000: stop.set()
try:
    solve(**args,execution_options=cfg,progress_callback=cb,abort_event=stop)
except InterruptedError as exc:
    rec['canceled']=str(exc)
else:
    raise AssertionError("cancel between frequencies was lost")
a.output.write_text(json.dumps(rec,indent=2)+'\n');print(rec)
