"""Offline product and physical replay checks on the real monostatic path."""
from unittest.mock import patch
import sys,resource,gc,json,hashlib
from time import perf_counter as clock
from scene import call,CASES,solver
from ghost_backend.linalg import sweep
from nested import Nested
from reuse import Responses
from timed import repeat
import numpy as np

def sha(a):return hashlib.sha256(a.tobytes()).hexdigest()
def rel(x,y):
    return float(np.linalg.norm(x-y)/max(1.e-300,np.linalg.norm(y)))
def delta(x,y):
    peak=np.max(abs(y),axis=0)
    assert np.all(peak>0)
    mask=abs(y)>=peak*1e-4
    z=x[mask]/y[mask]
    d=abs(x-y)/peak
    return dict(field=d.max(axis=0).tolist(),db=float(abs(20*np.log10(abs(z))).max()),
                phase=float(abs(np.angle(z,deg=True)).max()),low=int((~mask).sum()),
                null=float(d[~mask].max(initial=0.)),misses=int((d>1e-10).sum()))

def bench(a,h,x,seed):
    rng=np.random.default_rng(seed)
    z=rng.normal(size=(len(x),3))+1j*rng.normal(size=(len(x),3))
    acc=[rel(h.apply(z,t),a.matmul(z,t)) for t in (0,1,2)]
    assert np.isfinite(acc).all()
    data=[]
    for width in (2,24,180,256):
        rhs=np.ascontiguousarray(x[:,:width])
        ref=a.matmul(rhs)
        y=h.apply(rhs)
        err=rel(y,ref)
        assert np.isfinite(err)
        times=[[],[]]
        for rep in range(6):
            for k in ((0,1) if (seed+rep)%2==0 else (1,0)):
                fn=(a.matmul,h.apply)[k]
                begin=clock()
                out=fn(rhs)
                times[k].append(clock()-begin)
                del out
        data.append(dict(width=width,error=err,base=times[0],trial=times[1]))
    return dict(random=acc,times=data)
def run(key,scale):
    original=sweep.solve
    mesh=solver._build_linear_coupled_infos
    held={'standard':[],'nested':[],'maps':[]}
    responses=[]
    timed=[]
    exemplars={}
    checks=[]
    reports={}
    fields={}
    digests=[]
    active=[]
    angles=list(range(361))
    for mode in ('standard','nested','maps','dense'):
        seen=[]
        meshes=[]
        count=[]
        extra=0.
        def trace(m,*args,**kw):
            h=hashlib.sha256(np.array([n.xy for n in m.nodes],dtype='<f8').tobytes())
            h.update(np.asarray([(e.seg_type,e.ibc_flag,e.pos_mat,e.neg_mat,*e.node_ids) for e in m.elements],dtype='<i8').tobytes())
            meshes.append(h.hexdigest())
            return mesh(m,*args,**kw)
        def capture(factor,rhs,*args,**kw):
            nonlocal extra
            i=len(count)
            count.append(rhs.shape[1])
            a=factor.a
            if mode=='dense':
                y=original(factor,rhs,*args,**kw)
                item=dict(size=y.shape[1])
                for alg in held:
                    b,x=held[alg][i]
                    np.testing.assert_allclose(rhs,b,rtol=1e-13,atol=0.)
                    phys,eq=factor.backward_errors_by_column(x,rhs,rhs-a@x)
                    item[alg]=dict(physical=float(phys.max()),scaled=float(eq.max()),over=int(((phys>1e-12)|(eq>1e-12)).sum()),density=rel(x,y))
                checks.append(item)
                return y
            if i%2==0:
                assert len(a.far)>0 and rhs.shape[1]==256
                raw=hashlib.sha256()
                for row in a.near+a.far+a.dense_far:
                    raw.update(np.ascontiguousarray(row.u))
                    if row.v is not None:raw.update(np.ascontiguousarray(row.v))
                seen.append(raw.hexdigest())
                if mode=='maps':
                    active.append(Responses(factor.factor))
                if mode=='nested':
                    active.clear()
                    active.append(Nested(a))
                    active[0].info['inverse_bytes']=int(factor.factor.evidence['bytes'])
            if mode=='standard':
                y=original(factor,rhs,*args,**kw)
            elif mode=='maps':
                h=active[0]
                assert factor.factor.root is h.root
                with patch.object(h.root,'solve',h.invoke):
                    y=original(factor,rhs,*args,**kw)
                assert h.root is factor.factor.root
                if i%2==0:
                    begin=clock()
                    h.test(factor.factor,rhs,735+i)
                    extra+=clock()-begin
                else:
                    assert h.calls
                    responses.append(dict(h.info,calls=h.calls))
                    active.clear()
            else:
                h=active[0]
                with patch.object(a,'matmul',h.product):
                    y=original(factor,rhs,*args,**kw)
                if i%2==0:
                    begin=clock()
                    h.info.update(bench(a,h,y,713+i))
                    extra+=clock()-begin
                else:
                    assert h.calls
                    digests.append(dict(h.info,calls=h.calls))
                    active.clear()
            held[mode].append((rhs.copy(),y.copy()))
            exemplars.setdefault(mode,[]).append(sha(y))
            if mode=='standard' and i%2==1:
                begin=clock()
                timed.append(repeat(original,factor,[a for a,x in held[mode][-2:]]))
                extra+=clock()-begin
            return y
        gc.collect()
        start=clock()
        with patch.object(sweep,'solve',capture),patch.object(solver,'_build_linear_coupled_infos',trace):
            f,m,ghz,scene=call(key,scale,'dense' if mode=='dense' else 'compressed',angles)
        elapsed=clock()-start
        assert len(set(meshes))==1 and count==[256,105,256,105]
        reports[mode]=dict(components=seen,mesh=meshes[0],scene=scene,seconds=elapsed,bench=extra,
                    condition=m['condition_est_max'],stages=m['runtime_profile']['stage_seconds'],
                    digest=sha(f),n=m['dense_largest_system'],peak_to_date=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        fields[mode]=f
    assert len(digests)==2 and len(checks)==4
    assert len({(t['mesh'],t['scene']) for t in reports.values()})==1
    assert reports['standard']['components']==reports['nested']['components']
    assert len(responses)==2 and reports['maps']['components']==reports['standard']['components']
    assert len(timed)==2
    exact=[sum(a['hashes']==exemplars[a['mode']][2*i:2*i+2] for a in trial) for i,trial in enumerate(timed)]
    return dict(paired=timed,matched=exact,exemplars=exemplars,maps=responses,versus_dense=delta(fields['maps'],fields['dense']),versus_standard=delta(fields['maps'],fields['standard']),case=key,scale=scale,ghz=ghz,arms=reports,operators=digests,batches=checks,
           before=delta(fields['standard'],fields['dense']),after=delta(fields['nested'],fields['dense']),
           change=delta(fields['nested'],fields['standard']))
if __name__=='__main__':
    assert __debug__ and sys.argv[1] in CASES
    result=run(sys.argv[1],float(sys.argv[2]))
    with open(sys.argv[3],'x') as f:json.dump(result,f,allow_nan=False)
    print(result['case'],result['arms']['dense']['n'],[r['nested']/r['existing'] for r in result['operators']],result['after']['field'],flush=True)
