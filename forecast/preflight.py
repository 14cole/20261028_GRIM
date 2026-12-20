import sys,os,hashlib,resource,json,time
from pathlib import Path
from contextlib import nullcontext
import numpy as np
sys.path.insert(0, str(Path.cwd()))
from scripts.benchmark_twod_asymmetric import geometry
from ghost_backend.execution import options,selection,frequency_retry
from ghost_backend.twod import solver, checkpoints
from ghost_backend.twod.samples import compact_samples
from unittest.mock import patch
base=Path(__file__).resolve().parent
freqs=json.loads((base/'inputs.json').read_text())['frequencies']
class Planned(Exception):pass
def check(spec):
    label, budget, size, n, angles, store, action, *geom = spec.split(':')
    size,n,angles=map(int,(size,n,angles));budget=float(budget)
    s,d,_,units=geometry(geom[0] if geom else 'rotated80')
    if not geom:
        s['dielectrics']=[['1','disp1.csv'],['2','disp2.csv']];d=str(base)
    if size:
        for seg in s['segments']:seg['properties'][1]=str(size)
    fs=freqs[int(size==70 or n>40)][:n]
    assert len(fs)==n
    profile=dict(options.automatic_options(budget),mesh_strategy='global',assembly_threads=1,blas_threads=1)
    aa=np.linspace(0,360,angles,endpoint=False).tolist()
    orig=solver.solve_monostatic_rcs_2d_single_polarization
    orig_plan=selection.select_backend
    orig_pre=frequency_retry._preflight
    orig_cost=checkpoints._retained_sweep_bytes
    a=dict(tag=label,budget=budget,size=size,n=n,angles=angles,store=store,action=action,geometry=geom or 'rotated80')
    counts=[];plans=[];charged=[];costs=[];is_pre=[False]
    minimum=[];kind=[];unknowns=[]
    def pre(*args,**kw):
        is_pre[0]=True
        try:orig_pre(*args,**kw)
        finally:
            is_pre[0]=False
            a['pre_s']=round(time.perf_counter()-start,4)
        if action=='plan':raise Planned()
    def plan(*args,**kw):
        if is_pre[0]:charged.append(round((budget-options.allocated_memory_budget())*2**29))
        x=orig_plan(*args,**kw)
        if is_pre[0]:
            candidates=x['candidates']
            plans.append(x['selected'][0])
            kind.append('h' if candidates.get('compressed',{}).get('hmatrix') else 't')
            minimum.append(min(c['peak_gb'] for c in candidates.values()))
            unknowns.append(max(m['unknowns'] for m in x['meshes']))
        return x
    def cost(*args,**kw):
        r=orig_cost(*args,**kw)
        costs.append(r);return r
    def channel(*args,**kwargs):
        counts.append(options.option('factorization')[0])
        if action=='guard':raise Planned()
        if action.startswith('limit') and len(counts)>int(action[5:])*2:raise Planned()
        return orig(*args,**kwargs)
    start=time.perf_counter()
    with (patch.object(selection,'select_backend',plan),patch.object(frequency_retry,'_preflight',pre),patch.object(checkpoints,'_retained_sweep_bytes',cost),patch.object(solver,'solve_monostatic_rcs_2d_single_polarization',channel),compact_samples() if store=='compact' else nullcontext()):
        try:r=solver.solve_monostatic_rcs_2d(s,np.array(fs),aa,geometry_units=units,material_base_dir=d,execution_options=profile)
        except Planned:a['outcome']='stopped'
        except (ValueError,MemoryError) as e:a.update(outcome='refused' if not counts else 'late',msg=str(e)[:300])
        else:
            z=np.array([[x['rcs_amp_real'],x['rcs_amp_imag']] for x in r['samples']])
            assert z.shape==(2*n*angles,2) and np.isfinite(z).all()
            a.update(outcome='solved',gate=r['metadata']['quality_gate']['passed'],digest=hashlib.sha256(z.tobytes()).hexdigest())
    a.update(wall=round(time.perf_counter()-start,4),rss=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2),steps=len(charged),calls=len(counts),plans=''.join(plans),modes=''.join(counts),estimated=charged[-1] if charged else None,retained=costs,minimum=minimum,kind=''.join(kind),unknowns=unknowns)
    print(json.dumps(a,separators=(',',':')),flush=True)
for arg in sys.argv[1:]:check(arg)
