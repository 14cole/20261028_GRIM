"""Isolated research hooks for main at 9031e3af. Never modify a retained block."""
import hashlib,inspect,threading
from pathlib import Path
import numpy as np

events=[]
mutex=threading.Lock()

def record(**event):
    with mutex:events.append(event)

def summary():
    keys=('screen','hot','restore','refit','accepted','extra','skipped','dense')
    return {k:sum(x.get(k,0) for x in events) for k in keys}|{
        k:max((x.get(k,0.) for x in events),default=0.) for k in ('before','after','scaled')}

def enrich(base,scores):
    # Split the source axis into at most eight bins. Take the largest error
    # in each bin outside the original spread. Never add a zero score.
    u=scores.copy()
    u[base]=0.
    extra=[]
    edges=np.linspace(0,len(u),min(len(u),8)+1,dtype=int)
    for a,b in zip(edges[:-1],edges[1:]):
        i=a+int(u[a:b].argmax())
        if u[i]>0:extra.append(i)
    return np.union1d(base,np.asarray(extra,dtype=np.int64))

def measure(t,a,b,cols,lr,scaled):
    # Factors are transposed and in fit units on the cross path.
    lo,hi=np.searchsorted(t.sample_rows,[a,b])
    if not hi>lo:return None
    rows=t.sample_rows[lo:hi]
    cs=t.compression_columns[cols]
    rs=t.compression_rows[rows]
    truth=t.sample_values[lo:hi][:,cols]*cs
    truth*=rs[:,None]
    l,r=lr
    ans=(r[:,rows-a].T@l.T) if scaled else ((l[rows-a]@r)*cs)*rs[:,None]
    err=abs(truth-ans)
    total=err.sum(axis=1)
    # A full sampled row norm in unscaled units is already available.
    d=abs((truth-ans)/cs).sum(axis=1)
    den=rs*t.sample_norm[lo:hi]
    relative=d/np.maximum(den,1e-290)
    absolute=total/t.compression_norm
    if not np.isfinite(relative).all() or not np.isfinite(absolute).all():
        raise FloatingPointError('nonfinite block observation')
    return float(max(relative)),float(max(absolute)),err.max(axis=0),err

def install(h,arm):
    assert arm in ('guard','local','observe','energy')
    assert hashlib.sha256(Path(h.__file__).read_bytes()).hexdigest()=='33174230a303396074bddde4b4a7f4f691f356f454b784706c5a6e483c29c50b'
    assert not getattr(h,'_g50',False)
    # Pass access to the original pre-SVD pair down a local callback.
    # No extra arrays outlive the list. The data are still private to its worker.
    cross=inspect.getsource(h.cross_approximation)
    assert cross.count('result.append(recompress(basis, coeff, t*svd_fraction))')==1
    cross=cross.replace('compact=False):','compact=False, rescue=None):').replace(
        'result.append(recompress(basis, coeff, t*svd_fraction))',
        'result.append((rescue(len(result),basis,coeff,t*svd_fraction) if rescue else recompress(basis,coeff,t*svd_fraction)))')
    ctx=dict(vars(h))
    exec(cross,ctx)
    alt=ctx['cross_approximation']

    def workspace(target,a,b,columns):
        lo,hi=np.searchsorted(target.sample_rows,[a,b])
        return int(65536+(hi-lo+1)*len(columns)*160)
    def direct(target,a,b,columns,value,scales,cut,uv):
        if uv[1] is None:return uv
        with h._cross_allocation(workspace(target,a,b,columns)):
            x=measure(target,a,b,columns,uv,False)
            if x is None:
                record(skipped=1)
                return uv
            r,g=x[:2]
            hot=r>2e-12
            best=uv
            if hot and arm=='local':
                # Reuse the exact short block. No queries. At most one retry.
                u,v=scales
                better=h._compress_exact_list(value,u,v,.1*cut)
                if better[1] is not None:
                    y=measure(target,a,b,columns,better,False)
                    if y[0]<r and y[1]<=max(g,1e-12):
                        best=better
            record(screen=1,dense=1,hot=int(hot),restore=int(best is not uv),before=r,scaled=g,
                   after=r if best is uv else y[0])
            return best
    def correct(inputs,first,targets,a,b,columns,k,fetch,check,projection,fit_scales):
        rows,dims,tol,guess,rng,get,fraction,initial,compact=inputs
        m,n=dims
        heat=np.zeros(m)
        initial_rank=[]
        original=[]
        flagged=[]
        def rescue(i,basis,coeff,cut):
            t=targets[i]
            pair=h.recompress(basis,coeff,cut)
            initial_rank.append(pair[0].shape[1])
            x=measure(t,a,b,columns,pair,True)
            if x is None:
                record(skipped=1)
                original.append(None)
                return pair
            r,g=x[:2]
            hot=r>2e-12
            best=pair
            if hot and arm=='local':
                # Same skeleton, stricter retention only for the affected channel.
                with h._cross_allocation(65536+12*(basis.nbytes+coeff.nbytes)):
                    tighter=h.recompress(basis,coeff,.1*cut)
                    y=measure(t,a,b,columns,tighter,True)
                    if y[0]<r and y[1]<=max(g,1e-12):
                        x=y
                        best=tighter
            original.append(x[:2])
            if arm=='energy':
                # Aggregate position error over each calibration row.
                energy=np.linalg.norm(x[3],axis=1).max()*np.sqrt(len(columns))/t.compression_norm
                np.maximum(heat,x[2]/t.compression_norm,out=heat)
                if x[1]>2e-12 or energy>1.5e-12:
                    flagged.append(i)
            elif x[1]>2e-12:
                np.maximum(heat,x[2]/t.compression_norm,out=heat)
                flagged.append(i)
            record(screen=1,hot=int(hot),restore=int(best is not pair),before=r,scaled=g,after=x[0])
            return best
        def invoke(sample,proj,hook):
            return alt(rows,None,dims,tol,guess,rng,submatrix=get,svd_fraction=fraction,initial_rows=sample,
                       compact=compact,projection=proj,rescue=hook)[0]
        with h._cross_allocation(workspace(first,a,b,columns)+64*m):
            old=invoke(initial,projection,rescue)
            rank=max(initial_rank)
            if arm=='observe' or not flagged or not heat.any() or m*n>2**21:
                return old,rank
            base=h._spread(h._initial_count(m,guess),m) if initial is None else initial
            sample=enrich(base,heat)
            if len(sample)==len(base):return old,rank
            check()
            before=fetch.entries
            next_proj=None if projection is None else (projection[0],[])
            # A single selective re-interpolation. Keep both target lists
            # coupled and require improvement in the worst global contribution.
            with h._cross_allocation(65536+sum(l.nbytes+r.nbytes for l,r in old)):
                candidate=invoke(sample,next_proj,None)
                changed=[measure(t,a,b,columns,z,True) for t,z in zip(targets,candidate)]
                accept=(all(x is not None and x[0]<=max(y[0],2e-12) and x[1]<=max(y[1],1e-12)
                            for x,y in zip(changed,original))
                        and max(x[1] for x in changed)<.5*max(y[1] for y in original))
                record(refit=1,accepted=int(accept),extra=int(fetch.entries-before),node=int(k))
                if accept:
                    if projection is not None:projection[1][:]=next_proj[1]
                    return candidate,rank
            return old,rank
    src=inspect.getsource(h._assemble)
    # Interpose before unscaling and signing, keeping original ranks for
    # subsequent guesses. Always run original projection and final validation.
    left=src.index('            factors, _ = cross_approximation(')
    right=src.index('            result, ranks, dense',left)
    src=src[:left]+"""            args = (lambda c: normalized(np.arange(a,b),columns[c]), (w,m),fit_tolerances,guess,rng,
                    lambda c,r: normalized(a+r,columns[c]),svd_fraction/fit_fraction,initial,compact_sampling)
            factors, plan_rank = _correct(args,first,targets,a,b,columns,k,fetch,check,projection,fit_scales)
"""+src[right:]
    src=src.replace('return result, max(ranks),','return result, plan_rank,')
    before='                    result.append(BlockRow(k, a, b, ranges, u, v, 1 if v is not None else 2))'
    assert src.count(before)==1
    src=src.replace(before,"""                    u,v = _direct(targets[len(result)],a,b,columns,value,
                                    (row_scale[a:b],col_scale[columns]),svd_fraction*tol,(u,v))
"""+before)
    env=dict(vars(h),_direct=direct,_correct=correct)
    exec(src,env)
    h._assemble=env['_assemble']
    h._g50=True
