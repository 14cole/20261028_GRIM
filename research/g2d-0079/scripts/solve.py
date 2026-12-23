"""solve.py SPEC.json ARM OUT [key=value ...]: one fresh process, one arm, the normal strict 361-angle VV and HH request.

ARM: dense (direct right-hand sides), fmm (study profile `compact`), fmm_auto (the same under Automatic, to observe recovery), auto, compressed. Uses only the pinned source tree beside `src`."""
import sys,json,os,time,hashlib,traceback
from pathlib import Path
import numpy as np
spec,arm,out=json.load(open(sys.argv[1])),sys.argv[2],Path(sys.argv[3]);opt=dict(a.split('=',1) for a in sys.argv[4:])
SRC=Path(os.environ['G79_SRC']).resolve();sys.path[:0]=[str(SRC),str(SRC/'studies/fmm_backend')]
if arm.startswith('fmm'):os.environ['GHOST_HMATRIX_MIN_UNKNOWNS']='1'
from ghost_backend.twod import solver
from ghost_backend.execution.options import automatic_options,execution_scope
from ghost_backend.twod.samples import compact_samples
import cases,resource
assert Path(solver.__file__).resolve().is_relative_to(SRC)
UNITS=dict(units='meters',path='.')
def build(spec):
    if 'fixture' in spec:        # pinned shared fixture; its own units, frequency and order
        sys.path.append(os.environ['G79_FIXTURES']);import portfolio
        scene,path,units,ghz,degree=portfolio.make(SRC,spec['fixture']);UNITS.update(units=units,path=str(path));spec.update(ghz=ghz,degree=degree);return scene
    if 'loops' in spec:
        loops=[(np.array(p),q) for p,q in spec['loops']];mats=[(f,complex(*e),complex(*m)) for f,e,m in spec['materials']];ib=[(f,complex(*z)) for f,z in spec.get('ibcs',[])]
    else:loops,mats,ib=cases.cylinders(decode(spec['bodies']),spec.get('mesh_ghz',spec['ghz']),spec.get('density',20),spec.get('panels'))
    return cases.snapshot(spec['name'],loops,mats,ib,spec.get('open',False))
def decode(b):return [{k:complex(*v) if k in('eps','mu','zs') and isinstance(v,list) else decode(v) if k=='inside' else v for k,v in x.items()} for x in b]
def options(arm,threads,budget,degree,batch=256):
    o=dict(automatic_options(budget),basis_order=degree,mesh_strategy='global',angle_batch_size=batch,assembly_threads=threads,blas_threads=threads)
    if arm=='dense':o.update(factorization='dense',rhs_compression='off',dense_residual_storage='memory')
    elif arm in('auto','fmm_auto'):o.update(factorization='auto',rhs_compression='auto')
    else:o.update(factorization='compressed',rhs_compression='auto')
    return o
def request(scene,ghz,angles,arm,threads=1,budget=5.,degree=1,strict=True,**fmm):
    from contextlib import nullcontext
    scope=nullcontext(None)
    if arm.startswith('fmm'):
        import backend
        scope=backend.installed(profile=fmm.pop('profile','compact'),**fmm)
    with scope as events,execution_scope(options(arm,threads,budget,degree),limit_blas=True),compact_samples():
        r=solver.solve_monostatic_rcs_2d(scene,[ghz],list(map(float,angles)),geometry_units=UNITS['units'],material_base_dir=UNITS['path'],strict_quality_gate=strict,compute_condition_number=True)
    y=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in r['samples']]).reshape(-1,2)
    assert [x['polarization'] for x in r['samples'][:2]]==['VV','HH']
    return y,r['metadata'],events
if __name__=='__main__':
    angles=np.arange(361.) if 'angles' not in opt else np.linspace(*[float(v) for v in opt['angles'].split(',')][:2],int(opt['angles'].split(',')[2]))
    if 'scan' in spec:angles=np.linspace(*spec['scan'][:2],spec['scan'][2])
    doc=dict(name=spec['name'],arm=arm,ghz=spec.get('ghz'),options=opt);t=time.perf_counter();c=time.process_time()
    fmm={k:type(d)(v) if not isinstance(d,bool) else v=='1' for k,v in opt.items() for d in [dict(inverse_tolerance=1.,fmm_tolerance=1.,leaf=1,width=1,tolerance=1.,profile='')
.get(k)] if d is not None}
    try:
        scene=build(spec);doc['ghz']=spec['ghz'];y,m,ev=request(scene,spec['ghz'],angles,arm,int(opt.get('threads',spec.get('threads',1))),float(opt.get('budget',5)),int(opt.get('degree',spec.get('degree',1))),opt.get('strict','1')=='1',**fmm)
        g=m['quality_gate'];doc.update(status='accepted' if g['passed'] else 'gate failed',violations=g.get('violations'),n=m['dense_largest_system'],backend=m['linear_backend'],condition=m['condition_est_max'],
            residual=m['residual_norm_max'],rhs=m['dense_rhs_column_count'],stages={k:round(v,3) for k,v in m['runtime_profile']['stage_seconds'].items()},warnings=[str(w)[:300] for w in m.get('warnings',[])][:6],sha=hashlib.sha256(y.tobytes()).hexdigest())
        if ev is not None:doc['fmm']=[{k:(v if isinstance(v,(int,float,str,dict)) or v is None else str(v)) for k,v in e.items() if k!='sweep_compression'} for e in ev]
        np.save(str(out)+'.npy',y)
    except BaseException as e:
        doc.update(status='refused',error=type(e).__name__+': '+str(e)[:600],where=traceback.format_exc().strip().splitlines()[-4:-1])
    doc.update(seconds=round(time.perf_counter()-t,2),cpu=round(time.process_time()-c,2),peak_MiB=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    json.dump(doc,open(str(out)+'.json','w'),default=str);print({k:doc.get(k) for k in('name','arm','status','n','backend','condition','residual','seconds','peak_MiB','error')})
