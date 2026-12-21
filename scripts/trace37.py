"""Offline diagnostics only. Never run in a timed process."""
import sys
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from collections import defaultdict
from pathlib import Path

def proj(d,n):
    # Apply the product grid projector to canonical unit vectors, in slabs.
    out=np.empty((n,len(d["angles"])),complex)
    for a in range(0,n,128):
        ids=np.arange(a,min(a+128,n))
        e=np.zeros((n,len(ids)),complex)
        e[ids,np.arange(len(ids))]=1.
        def part(tag):
            builder=d[tag+"density_builder"]
            return d["rcs"]._farfield_linear_density_many(
                d['mesh'],builder(e),d['k0'],d['angles'],d[tag+'potential'],
                element_mask=d[tag+'element_mask'],projection='grid',order=d['order'])
        v=part("")
        if d['second_potential'] is not None:v+=part("second_")
        out[ids]=v
    return out

def instrument(driver,arm,path):
    from ghost_backend.linalg import sweep
    old=sweep.solve
    rows=[]
    batch=[]
    def capture(factor,b,*a,**kw):
        sol=old(factor,b,*a,**kw)
        j=len(rows)
        if not batch and arm=='dense':
            d=sys._getframe(2).f_locals
            np.save(path/f'p{j}',proj(d,len(b)))
        batch.append((sol.copy(),b.copy()))
        if len(batch)==2:
            x,y=map(np.hstack,zip(*batch))
            batch.clear()
            if arm=='dense':
                np.save(path/f'x{j}',x)
                rows.append({})
            else:rows.append(split(path,j,factor.a,x,y))
        return sol
    sweep.solve=capture
    return rows

def norm(x):
    return float(abs(x).max(initial=0.))

def split(path,j,h,x,b):
    load=lambda k:np.load(path/(k+str(j)+'.npy'),mmap_mode='r')
    a,p,d=map(load,['a','p','x'])
    ref=np.load(path/'fields.npy')[:,j]
    f=(p*d).sum(axis=0)
    alpha=np.vdot(f,ref)/np.vdot(f,f)
    scale=norm(ref)
    mismatch=norm(alpha*f-ref)/scale
    assert mismatch<1.e-12,(j,alpha,mismatch)
    z=lu_solve(lu_factor(a),alpha*p/scale,trans=1)
    lab=np.full(len(x),-1)
    layout=h.oracle.layout
    for (i,side),(o,n) in layout['dof_map'].items():
        lab[o:o+n]=2*i+int(side=='plus')
    assert lab.min()==0 and lab.max()==3
    predicted=(alpha*p*(x-d)).sum(axis=0)/scale
    bypart=defaultdict(lambda:np.zeros(len(ref),complex))
    bycell=defaultdict(lambda:np.zeros(len(ref),complex))
    bylist=[]
    count=0
    for typ,group in [('near',h.near),('full',h.dense_far),('far',h.far)]:
        for r in group:
            ii=h.order[r.start:r.stop]
            jj=h.order[r.columns]
            delta=a[np.ix_(ii,jj)]-r.values()
            count+=delta.size
            accum=np.zeros_like(predicted)
            for i in np.unique(lab[ii]):
                I=np.flatnonzero(lab[ii]==i)
                for k in np.unique(lab[jj]):
                    J=np.flatnonzero(lab[jj]==k)
                    entry=delta[np.ix_(I,J)]
                    if not entry.any():continue
                    part=(z[ii[I]]*(entry@x[jj[J]])).sum(axis=0)
                    accum+=part
                    bycell[str(i)+str(k)]+=part
            bypart[typ]+=accum
            if typ=='far':bylist.append((norm(accum),int(r.row),r.u.shape[1],len(ii),len(jj),accum))
    assert count==a.size
    bypart['solve']=(z*(h.matmul(x)-b)).sum(axis=0)
    bypart['dense']=(z*(b-a@d)).sum(axis=0)
    clo=norm(predicted-sum(bypart.values()))
    obs=(np.load(path/"fields.npy")[:,j])
    np.save(path/f"pred{j}",predicted)
    np.save(path/f"parts{j}",sum(bypart.values()))
    peak=int(abs(predicted).argmax())
    def report(q):
        return [norm(q),float(q[peak].real),float(q[peak].imag)]
    ranked=sorted(bylist,key=lambda v:v[0],reverse=True)
    return dict(pol=h.oracle.pol,alpha=[alpha.real,alpha.imag],projector=mismatch,
                pred=report(predicted),peak=peak,closure=clo,
                parts={k:report(v) for k,v in bypart.items()},
                cells={k:report(v) for k,v in sorted(bycell.items())},
                lists=len(ranked),top=[list(v[1:5])+report(v[-1]) for v in ranked[:4]],
                omit=[norm(predicted-sum(v[-1] for v in ranked[:k])) for k in [1,2,4]])
