import argparse, json, sys, time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('tree',type=Path);p.add_argument('out',type=Path);p.add_argument('--grant',type=float,default=1.5);p.add_argument('--ghz',type=float,default=60);p.add_argument('--gap',type=float,default=12);p.add_argument('--control',action='store_true');p.add_argument('--recover',action='store_true');a=p.parse_args()
sys.path.insert(0,str(a.tree/'tools/GHOST'))
import numpy as np
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution import options as opt
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod import solver as S
from ghost_backend.execution.selection import select_backend
opts=dict(opt.EFFICIENT_DEFAULTS,dense_residual_storage='disk',ram_budget_gib=a.grant,assembly_threads=2)
kwargs=dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(Path('pentagon.geo').read_text())),frequencies_ghz=[a.ghz],elevations_deg=list(range(0,360,2)),geometry_units='meters')
start=time.monotonic();progress=[];rec={'grant_gib':a.grant,'ghz':a.ghz,'opts':opts}
def msg(i,n,m):
    if not progress or m!=progress[-1][1]:
        progress.append([round(time.monotonic()-start,3),m])
        if any(t in m.lower() for t in ['reject','fallback','dense','degree','quadratic','cubic']):print(progress[-1],flush=True)
with opt.cpu_allocation_scope(2),opt.execution_scope(opts,limit_blas=True),linear_precision('double'),compact_samples():
    plan=select_backend(kwargs,opts,certified=True)
    rec['planner']={k:plan.get(k) for k in ('selected','retry_order','admission_budget_gib','reason')}
    rec['mesh_forecasts']=[{k:r.get(k) for k in ('polynomial_degree','unknowns','phase','backend_peak_gib')}|{'dense_storage':r['backend_memory_plans']['dense']['residual_storage']} for r in plan['meshes']]
    print(rec['planner'],rec['mesh_forecasts'],flush=True)
    target=0 if a.control else int(a.grant*2**30-a.gap*2**20)
    rec['before_mib']=S._process_rss_bytes()/2**20
    ballast=np.ones(max(0,int(target-S._process_rss_bytes())),dtype=np.uint8)
    rec['ballast_mib']=ballast.nbytes/2**20;rec['at_entry_mib']=S._process_rss_bytes()/2**20
    try:
        from ghost_backend.execution.recovery import RecoveryRun
        from ghost_backend.runs.quality import solver_report_text
        store=RecoveryRun.create(a.out.with_suffix('.recovery'),kwargs,opts,'double',True) if a.recover else None
        r=run_fresh(S.solve_monostatic_rcs_2d_certified,dict(kwargs,progress_callback=msg),opts,'double',True,frequency_workers=1,recovery=store)
        rec.update(outcome='published',metadata=r['metadata'])
        if store:
            saved=RecoveryRun.open(store.directory).result()['metadata']
            rec['reopened_rejections']=saved.get('dense_mesh_rejections',[])
            rec['reopened_report']=solver_report_text(saved)
        np.savez(a.out.with_suffix('.npz'),**{ch:np.array([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in r['co_solved_samples'][ch]]) for ch in ('VV','HH')})
    except Exception as e:
        rec.update(outcome=type(e).__name__,message=str(e),metadata=getattr(e,'solver_diagnostics',{}),attrs=getattr(e,'dense_mesh_rejections',None))
rec.update(wall_s=time.monotonic()-start,progress=progress)
a.out.write_text(json.dumps(rec,default=str))
print(rec['outcome'],rec.get('attrs'),rec['metadata'].get('dense_mesh_rejections'),rec['wall_s'],flush=True)
