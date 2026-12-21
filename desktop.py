"""End-to-end public API. Include automatic scheduling, recovery and parent retries."""
import time, sys, json, resource, hashlib, tempfile
from pathlib import Path
import numpy as np
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options, execution_scope
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.twod import solver
from shapes import geometry
case,cb,team,style,panels,count=sys.argv[1:]
freq=[.35,.53,.28,.44,.31,.48,.33,.37][:int(count)]
root=Path(fs.__file__).resolve().parents[2]
g,folder,units=geometry(root,case)
for s in g['segments']:
    s['properties'][1]=panels
opts=automatic_options(5. if team=='auto' else 4.)
args=dict(geometry_snapshot=g,material_base_dir=folder,geometry_units=units,
          frequencies_ghz=freq,strict_quality_gate=True,compute_condition_number=True)
solve=solver.solve_monostatic_rcs_2d
if style=='bi':
    args.update(incidence_angles_deg=[13.,89.],observation_angles_deg=list(range(73)))
    opts.update(factorization='dense')
    solve=solver.solve_bistatic_rcs_2d
else:
    args.update(elevations_deg=list(range(361)))
if team!='auto':
    opts.update(assembly_threads=1,blas_threads=1,mesh_strategy='adaptive' if style=='adaptive' else 'global')
events=[];finished=[];closes=[]
def report(i,n,msg):
    events.append((i,n))
if cb=='on':args.update(progress_callback=report)
def complete(f,r):
    assert f not in finished
    finished.append(f)
close=fs._close
def log(*args):
    t=time.perf_counter()
    try:close(*args)
    finally:closes.append(time.perf_counter()-t)
fs._close=log
with tempfile.TemporaryDirectory() as folder, execution_scope(opts,limit_blas=True):
    rec=RecoveryRun.create(folder,args,opts,'double',False) if style=='recovery' else None
    start=time.perf_counter()
    result=run_fresh(solve,args,opts,'double',False,frequency_workers=team if team=='auto' else int(team),
                     recovery=rec,on_frequency_complete=complete)
    elapsed=time.perf_counter()-start
    meta=result['metadata'];details=meta['frequency_execution'];rows=result['samples']
    assert sorted(freq)==sorted(finished) and details['mode']=='parallel' and details['maximum_active_workers']>=2
    assert details['units_lost_to_worker_failure']==0 and len(closes)==1 and not fs.mp.active_children()
    assert (not events) if cb=='off' else events[-1][0]==events[-1][1]
    if rec:assert rec.completed()==freq and rec.manifest['state']=='completed'
    assert len(rows)==(292 if style=='bi' else 722)*len(freq)
    assert list(dict.fromkeys(r['frequency_ghz'] for r in rows))==freq
    if style!='bi':
        assert [(r['frequency_ghz'],r['theta_inc_deg'],r['polarization']) for r in rows]==[
             (f,i,p) for f in freq for i in range(361) for p in ('VV','HH')]
    assert meta['quality_gate']['passed']
    x=np.asarray([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows],'<c16')
    assert np.isfinite(x).all()
    print(json.dumps(dict(case=case,n=len(x),seconds=elapsed,close=closes[0],active=details['maximum_active_workers'],
        deferred=details['units_deferred_for_memory'],events=len(events),digest=hashlib.sha256(x.tobytes()).hexdigest(),
        rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,child_rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,
        stages=meta['runtime_profile']['stage_seconds'])))
