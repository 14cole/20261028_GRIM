from argparse import ArgumentParser
ap=ArgumentParser();ap.add_argument('root');ap.add_argument('mode',choices=('direct','fresh'));ap.add_argument('--nf',type=int,default=4);ap.add_argument('--output',required=True);ap.add_argument('--grant',type=float,default=.65)
a=ap.parse_args()
from pathlib import Path
import os,resource,sys,json,time
os.environ['OPENBLAS_NUM_THREADS']=os.environ['OMP_NUM_THREADS']='1'
sys.path.insert(0,str(Path(a.root).resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey as survey
src=Path(a.root)/'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
snap,base=load_geometry_snapshot(str(src.resolve()),{});snap['segments'][0]['properties'][1]='6'
p=dict(automatic_run('bistatic')['execution_options'], ram_budget_gib=a.grant, factorization='compressed',assembly_threads=1,blas_threads=1)
args=dict(frequencies_ghz=[.22+i*.01 for i in range(a.nf)],incidence_angles_deg=[i*2. for i in range(180)],
          observation_angles_deg=[i/2. for i in range(720)],geometry_snapshot=snap,material_base_dir=base,geometry_units='meters')
r=dict(grant_gib=a.grant,mode=a.mode,frequencies=a.nf,angles=[180,720],plain=True)
with cpu_allocation_scope(1):
    try:
        value=survey(**args, execution_options=p) if a.mode=='direct' else run_fresh(survey,args,p,'double',False,frequency_workers=1)
    except MemoryError as e:
        r.update(outcome='refused',reason=str(e))
    else:
        r.update(outcome='published',rows={k:len(t) for k,t in value['co_solved_samples'].items()})
r['maxrss_mib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
if r['outcome']=='published':
    import hashlib
    import numpy as np
    r['field_sha256']={}
    for pol, tab in value['co_solved_samples'].items():
        arr=np.fromiter((complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in tab), dtype='<c16', count=len(tab))
        r['field_sha256'][pol]=hashlib.sha256(arr).hexdigest()
Path(a.output).write_text(json.dumps(r,indent=2));print(r)
