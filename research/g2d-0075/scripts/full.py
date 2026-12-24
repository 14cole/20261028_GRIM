"""full.py SPEC ARM OUT: one normal strict request, recording every solution column, every right-hand side and, for Dense, the exact matrix.
G79_SRC selects the RC1 or candidate tree. Counts how often each new kernel answered or declined."""
import sys,json,os
from unittest.mock import patch
import solve,numpy as np,time,resource,hashlib
from solve import solver,spec,arm,out,build,request
import ghost_backend.linalg.sweep as sweep
rec=[];used={};real_fields,real_sweep=solver._solve_fields,sweep.solve
def fields(mesh,matrix,*a,**k):
    rec.append(dict(x=[],b=[],A=np.array(matrix,complex) if arm=='dense' else None,kind=type(matrix).__name__));return real_fields(mesh,matrix,*a,**k)
def sweeps(f,rhs,*a,**k):b=np.array(rhs);x=real_sweep(f,rhs,*a,**k);rec[-1]['b'].append(b);rec[-1]['x'].append(np.array(x));return x
ctx=[patch.object(solver,'_solve_fields',fields),patch.object(sweep,'solve',sweeps)]
try:
    from ghost_backend.twod.assembly.native import construction as c
    for name in('shared','recurrence','moments'):
        def make(name,f):
            def g(*a):r=f(*a);u=used.setdefault(name,[0,0]);u[r is None]+=1;return r
            return g
        ctx.append(patch.object(c,name,make(name,getattr(c,name))))
except ImportError:pass
for p in ctx:p.start()
doc=dict(name=spec['name'],arm=arm);t=time.time()
try:
    y,m,_=request(build(spec),spec['ghz'],np.arange(361.),arm,1,8.,spec.get('degree',1),os.environ.get('STRICT','1')=='1');np.save(str(out)+'.npy',y)
    doc.update(status='accepted' if m['quality_gate']['passed'] else 'gate off',n=m['dense_largest_system'],condition=m['condition_est_max'],residual=m['residual_norm_max'],backend=m['linear_backend'],sha=hashlib.sha256(y.tobytes()).hexdigest()[:16])
    for i,r in enumerate(rec):
        np.savez(f'{out}-{i}.npz',x=np.hstack(r['x']),b=np.hstack(r['b']))
        if r['A'] is not None:np.save(f'{out}-{i}-A.npy',r['A'])
except Exception as e:doc.update(status='refused',error=type(e).__name__+': '+str(e)[:400])
doc.update(kinds=[r['kind'] for r in rec],kernels=used,seconds=round(time.time()-t,1),peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)
json.dump(doc,open(str(out)+'.json','w'));print(json.dumps(doc))
