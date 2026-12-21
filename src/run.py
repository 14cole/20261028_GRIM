"""Memory and scheduling probe for fresh solves. Launch as a script, one sweep at a time."""
import time,threading,sys,os,resource,json,hashlib,tempfile
from pathlib import Path
G=Path(os.environ['G'])
sys.path.insert(0,str(G))
os.environ['GHOST_2D_MIRROR_LU']='0'
import numpy as np
from ghost_backend.execution import frequency_sweep as fs
from ghost_backend.execution.options import automatic_options,execution_scope
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d as solver
from ghost_backend.twod.samples import compact_samples
import job

def sample():
    graph={}
    for entry in Path('/proc').glob('[0-9]*/stat'):
        try:
            pid=int(entry.parent.name)
            parent=int(entry.read_text().rsplit(')',1)[1].split()[1])
            graph.setdefault(parent,[]).append(pid)
        except (OSError,ValueError,IndexError):pass
    pending=[os.getpid()]
    seen=set()
    total=np.zeros(3)
    while pending:
        pid=pending.pop()
        if pid in seen:continue
        seen.add(pid)
        try:
            top=Path('/proc')/str(pid)
            fields={l.split(':')[0]:float(l.split()[1])/1024 for l in (top/'smaps_rollup').read_text().splitlines()[1:] if ':' in l and ' kB' in l}
            total+=np.array([fields['Rss'],fields['Pss'],fields['Private_Clean']+fields['Private_Dirty']])
            pending.extend(graph.get(pid,()))
        except (OSError,KeyError):continue
    return total

def setup(name):
    units='meters'
    if name in ('blob3','trap2','kite3'):
        from scripts.benchmark_twod_asymmetric import geometry
        s,d,_,unit=geometry(name)
        return s,d,unit
    if name=='foil':
        path=G/'ghost_backend/airfoil.geo';units='inches'
    elif name.startswith('type'):
        path=G/'ghost_backend/geometry/geometries/material_examples'/(name+'.geo')
    else:path=G/'scripts/benchmark_geometries'/(name+'.geo')
    s,d=load_geometry_snapshot(str(path),{})
    return s,d,units
def run():
    name,tag,freq,budget,nworkers,threads,*arg=sys.argv[1:]
    fr=list(map(float,freq.split(',')))
    budget=None if budget=='auto' else float(budget)
    nw=nworkers if nworkers=='auto' else int(nworkers)
    nt=threads if threads=='auto' else int(threads)
    opt=dict(x.split('=',1) for x in arg)
    s,d,units=setup(name)
    rec=dict(name=name,tag=tag,f=fr,budget=budget,pool=nw,threads=nt,parameters=opt,plans=[],finished=[])
    angles=np.linspace(0,360,int(opt.get('angles',361))).tolist()
    args=dict(geometry_snapshot=s,material_base_dir=d,geometry_units=units,frequencies_ghz=fr,elevations_deg=angles,strict_quality_gate=False,compute_condition_number=True)
    options=dict(automatic_options(budget),mesh_strategy='global',assembly_threads=nt,blas_threads=nt,angle_batch_size=int(opt.get('batch',256)),rhs_compression=opt.get('rhs','auto'),factorization=opt.get('method','automatic'))
    if 'storage' in opt:options['dense_residual_storage']=opt['storage']
    if 'degree' in opt:options['basis_order']=int(opt['degree'])
    if 'size' in opt:
        for seg in s['segments']:
            seg['properties'][1]=str(int(opt['size']))
    if 'fail' in opt:os.environ['INJECT']=opt['fail']
    if 'mode' in opt:os.environ['GHOST_HMATRIX_EXPERIMENT']=opt['mode']
    rec['snapshot']=hashlib.sha256(json.dumps([{k:v for k,v in s.items() if k!='source_path'},units],sort_keys=True).encode()).hexdigest()
    strategy=opt.get('trial','control')
    assert strategy in ('control','trim','pad','both')
    os.environ['HEAP_PROBE']=str(int(strategy in ('trim','both')))
    p=fs._plan
    def plan(*a,**kw):
        jobs=p(*a,**kw)
        from slack import pad
        extra=0.
        if (strategy in ('pad','both') and nw=='auto' and options['factorization']=='automatic'
                and not a[2] and len(jobs)==len(fr)):
            extra=pad(jobs,a[4],a[5])
        rec['plans'].append(dict(extra=extra,workers=a[4],available=a[5],jobs=[dict({k:v for k,v in z.items() if k!='selection'},backend=(z.get('selection') or {}).get('selected')) for z in jobs]))
        return jobs
    fs._plan=plan
    submit=fs.ProcessPoolExecutor.submit
    def trace(self,fn,*args,**kw):
        return submit(self,job.worker if fn is fs._compute else fn,*args,**kw)
    fs.ProcessPoolExecutor.submit=trace
    def done(f,r):
        m=r['metadata']
        profile=m.get('runtime_profile',{})
        cs=m.get("compressed_factors",[]) or []
        extra=dict(ranks=[{k:op['compressed'][k] for k in ('max_rank','retained_bytes','geometry_coefficients') if k in op.get('compressed',{})} for op in cs],
                   irank=max([q['max_rank'] for op in cs for q in op.get('preconditioners',[])]+[0]),
                   diagnostics={k:v for k,v in m.get('quality_gate',{}).items() if isinstance(v,(float,int,bool))},
                   profile_keys=sorted(k for k in m if 'rhs' in k or 'resid' in k or 'angular' in k))
        rec['finished'].append(dict(**extra,f=f,t=time.perf_counter()-start,n=m.get('dense_largest_system'),attempts=m.get('backend_selection',{}).get('failed_attempts',[]),selection=m.get('backend_selection',{}).get('selected'),backend=m.get('linear_backend'),gate=m['quality_gate']['passed'],cond=m.get('condition_est_max'),wall=profile.get('wall_seconds'),stages=profile.get('stage_seconds'),grant=m.get('frequency_worker')))
        print(tag, f, m.get("dense_largest_system"),m.get('linear_backend'),round(rec['finished'][-1]['t'],2),m['quality_gate']['passed'],flush=True)
        Path("raw",tag+"-status.tmp").write_text(json.dumps(rec["finished"],default=str))
    stop=threading.Event()
    samples=[]
    def monitor():
        while not stop.is_set():
            samples.append((time.perf_counter(),*sample()))
            stop.wait(.25)
    with tempfile.TemporaryDirectory() as tmp:
        os.environ['TRACE']=tmp
        tracker=threading.Thread(target=monitor,daemon=True)
        tracker.start();start=time.perf_counter()
        try:
            with execution_scope(options,limit_blas=True),compact_samples():
                r=run_fresh(solver,args,options,'double',False,frequency_workers=nw,on_frequency_complete=done)
            rec.update(wall=time.perf_counter()-start,exec=r['metadata']['frequency_execution'])
            v=r['samples']
            assert [(a['frequency_ghz'],a['theta_inc_deg'],a['polarization']) for a in v]==[(f,x,p) for f in fr for x in angles for p in ['VV','HH']]
            fields=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in v]).reshape(len(fr),len(angles),2)
            assert np.isfinite(fields).all()
            rec.update(digest=hashlib.sha256(fields.tobytes()).hexdigest(),gates=all(x['gate'] for x in rec['finished']))
            np.save('raw/'+tag,fields)
        finally:
            stop.set();tracker.join()
            jobs=[json.loads(x.read_text()) for x in Path(tmp).glob('*.json')]
            for j in jobs:
                j['start']-=start;j['end']-=start
            rec['jobs']=sorted(jobs,key=lambda x:x['start'])
            ts=np.asarray(samples)
            ts[:,0]-=start
            rec['peak_mib']=ts[:,1:].max(axis=0).tolist()
            rec['samples']=len(ts)
            np.savez_compressed('raw/'+tag+'-samples.npz',ts=ts)
            Path('raw',tag+'.json').write_text(json.dumps(rec,default=str))
    print(tag,round(rec['wall'],3),rec['exec'].get('maximum_active_workers'),[round(x) for x in rec['peak_mib']],rec['gates'],[x['n'] for x in rec['finished']], flush=True)
if __name__=='__main__':run()
