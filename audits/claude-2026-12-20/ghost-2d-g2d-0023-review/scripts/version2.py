"""Real Linux operator, recorded validation draws. An optional sampled-row refusal exercises late recovery."""
from pathlib import Path
import json,sys,os,resource,time,hashlib
from unittest.mock import patch
import numpy as np
from run import solver,execution_scope,compact_samples
from ghost_backend.linalg import sweep
from ghost_backend.compressed import hmatrix as hm
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.linalg.workspace import equilibrated_scaling_and_norm_1,equilibrated_backward_errors
from validate import compare
from types import SimpleNamespace

def run(tag,folder,threads=4,width=27,mode='auto',trigger='0',audit='1',seed='0'):
    case=json.loads(Path('fixtures/coatSkew.json').read_bytes())
    assert hashlib.sha256(json.dumps(case,sort_keys=True,separators=(',',':')).encode()).hexdigest()=='c0889aeb393deae8c0ab75bbbcb9758baf016a98360421342cf6fc6af4369e3c'
    threads,width,trigger,audit,seed=map(int,[threads,width,trigger,audit,seed])
    dense=mode=='lu'
    tagpath=Path('raw',tag+'.json')
    assert not tagpath.exists()
    os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'
    settings=dict(assembly_threads=threads,blas_threads=threads,basis_order=3,angle_batch_size=width,
                  rhs_compression='off' if dense else mode,factorization='dense' if dense else 'compressed',mesh_strategy='global',dense_residual_storage='auto')
    ref=Path(folder)
    calls=[];probes=[];ids={};events=[];times=[];buffers=[[],[]];maps=[];worst=[];injected=[];samples=[]
    recorded=[4301725588168052841,4318624578852667525] if seed==0 else [seed,seed+1]
    def draw(bits):
        assert bits==63
        value=recorded[len(times)] if len(times)<2 else 3007+len(times)
        times.append(value)
        return value
    orig=sweep.solve
    def batch(factor,rhs,*a,**kw):
        identity=id(factor.event)
        if identity not in ids:
            ids[identity]=len(ids)
            events.append(factor.event)
            if dense and audit:np.save(ref/f'a{ids[identity]}',factor.a)
            if not dense:
                op=factor.a
                maps.append(SimpleNamespace(tree=op.tree,order=op.order.copy(),sample_rows=op.sample_rows.copy()))
                samples.append([int(v) for v in op.order[op.sample_rows]])
        channel=ids[identity]
        gen=lambda:getattr(factor.a,'assembly_generation',0)
        before=gen()
        t=time.perf_counter()
        x=orig(factor,rhs,*a,**kw)
        calls.append([channel,before,gen(),rhs.shape[1],time.perf_counter()-t])
        if audit:
            buffers[channel].append((rhs.copy(),x.copy(),gen()))
        return x
    recon=HMatrixFactor.reconstruction_errors
    def check(f,x,b,r):
        result=recon(f,x,b,r)
        probes.append([ids.get(id(f.event),-1),int(f.a.assembly_generation),float(max(result[0]))])
        return result
    sampled=HMatrixFactor.sampled_errors
    def guarded(f,x,b):
        v=sampled(f,x,b)
        if (trigger and not injected and ids.get(id(f.event))==1 and
                sum(c[0]==1 for c in calls)==trigger-1 and not f.a.assembly_generation):
            injected.append([len(calls),b.shape[1],float(max(v))])
            return np.full_like(v,2e-12)
        if os.environ.get('SECOND') and len(injected)==1 and ids.get(id(f.event))==1 and f.a.assembly_generation==1:
            injected.append([len(calls),b.shape[1],float(max(v))])
            return np.full_like(v,2e-12)
        return v
    start=time.perf_counter()
    with execution_scope(settings,limit_blas=True),compact_samples(),patch.object(hm,'secrets',SimpleNamespace(randbits=draw)),patch.object(sweep,'solve',batch),patch.object(HMatrixFactor,'reconstruction_errors',check),patch.object(HMatrixFactor,'sampled_errors',guarded):
        res=solver(case,[1.0],list(range(361)),geometry_units='meters',strict_quality_gate=False,compute_condition_number=True)
    elapsed=time.perf_counter()-start
    peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    m=res['metadata']
    x=np.array([complex(z['rcs_amp_real'],z['rcs_amp_imag']) for z in res['samples']]).reshape(361,2)
    if dense:np.save(ref/'reference',x)
    metrics=compare(x,np.load(ref/'reference.npy')) if audit else {}
    if tag.endswith('base'):np.save(ref/'first',x)
    if (ref/'first.npy').exists():
        x0=np.load(ref/'first.npy')
        metrics.update(changed=np.sum(x!=x0,axis=0).tolist(),delta=compare(x,x0)['field'])
    checks=[]
    if audit:
        for chan,z in enumerate(buffers):
            # Replays overwrite output from the beginning. Retain only the last full sweep.
            final=[];n=0
            for item in reversed(z):
                final.append(item);n+=item[0].shape[1]
                if n==361:break
            assert n==361
            A=np.load(ref/f'a{chan}.npy',mmap_mode='r')
            norm=np.linalg.norm(A,np.inf);sc=equilibrated_scaling_and_norm_1(A)
            for b,y,g in reversed(final):
                r=b-A@y
                ph=np.max(abs(r),axis=0)/(norm*np.max(abs(y),axis=0)+np.max(abs(b),axis=0))
                eq=equilibrated_backward_errors(y,b,r,sc)
                if not dense:
                    col=int(np.argmax(ph))
                    worst.append([int(np.argmax(abs(r[:,col]))),float(ph[col])])
                checks.append([chan,g,len(ph),float(max(ph)),float(max(eq)),int(sum(ph>1e-12)),int(sum(eq>1e-12))])
    target={}
    if worst:
        from inspect_case import locate
        worst=worst[-sum(c[0]==1 for c in checks):]
        row,peak=max(worst,key=lambda a:a[1])
        target=dict(row=row,included=row in samples[1],seed=locate(maps[1],worst),peak=peak)
    out=dict(target=target,tag=tag,n=m['dense_largest_system'],wall=elapsed,threads=threads,width=width,mode=mode,
             calls=calls,probes=probes,draws=times,condition=m['condition_est_max'],gate=bool(m['quality_gate']['passed']),
             backend=m['linear_backend'],events=[{k:v for k,v in op.items() if k in ('sweep_compression','tightened_operator_tolerance') or 'generation' in k} for op in events],
             rss=peak,sha=hashlib.sha256(x.tobytes()).hexdigest(),checks=checks,injected=injected,samples=samples,**metrics)
    with tagpath.open('x') as f:json.dump(out,f,allow_nan=False)
    print(tag,round(elapsed,2),out['n'],out['gate'],len(times),len(calls),[b[:4] for b in calls if b[1]!=b[2]],metrics.get('field'),metrics.get('changed'),sum(x[5] for x in checks),sum(x[6] for x in checks),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
