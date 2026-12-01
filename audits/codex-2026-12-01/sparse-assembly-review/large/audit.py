"""Audit the initial shared operator; deliberately exit before factorization in this separate job."""
from pathlib import Path
import sys, os, runpy, time, json
import numpy as np
base=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(os.environ['GRIM_ROOT'])/'tools/GHOST'))
from ghost_backend.compressed import hmatrix as h
tol,gate=map(float,sys.argv[1:3]);tag=sys.argv[3];dest=base/'results'/tag
validate=h.HMatrixOperator._validate
assemble=h._assemble
class Finished(BaseException): pass
refusals=[]
def inspect(t):
    try:validate(t)
    except h.HMatrixRejected as e:refusals.append(str(e))
h.HMatrixOperator._validate=inspect
def audit(oracle,targets):
    t0=time.perf_counter();assemble(oracle,targets);build_s=time.perf_counter()-t0
    first=targets[0]
    blocks=[{r.row:r for r in t.far+t.dense_far} for t in targets]
    sums=np.zeros((len(targets),2,first.n));entries={}
    fetch=h._Fetcher(oracle,first.order,lambda:None)
    for k,b in blocks[0].items():
        rows=np.arange(b.start,b.stop);cols=b.columns; maxs=np.zeros((len(targets),2))
        for offset in range(0,len(rows),96):
            rr=rows[offset:offset+96];exact=fetch(rr,cols)
            for i,(t,v) in enumerate(zip(targets,exact)):
                sub=blocks[i][k];u=sub.u[offset:offset+len(rr)]
                error=abs((u if sub.v is None else u@sub.v)-v)
                normal=error.sum(axis=1)/t.operator_norm
                scaled=(error@t.compression_columns[cols])*t.compression_rows[rr]/t.compression_norm
                for j,vals in enumerate((normal,scaled)):
                    sums[i,j,rr]+=vals
                    maxs[i,j]=max(maxs[i,j],float(max(vals)))
        entries[str(k)]=dict(m=len(rows),w=len(cols),maxima=maxs.tolist())
    np.savez_compressed(str(dest)+'.npz',row_error=sums,sample=first.sample_rows,order=first.order)
    norm=[dict(phys=t.operator_norm,scaled=t.compression_norm,gate_phys=t.sampled_row_error,gate_scaled=t.scaled_sampled_row_error,compression=t.tolerance) for t in targets]
    out=dict(tol=tol,gate=gate,n=first.n,far_lists=len(entries),bad_release=sum(np.max(x['maxima'])>1e-11 for x in entries.values()),bad_experimental=sum(np.max(x['maxima'])>gate for x in entries.values()),aggregate=sums.max(axis=2).tolist(),maxima=entries,targets=norm,gate_rejections=refusals,entries=fetch.entries,build_s=build_s,verify_s=time.perf_counter()-t0-build_s)
    Path(str(dest)+'.json').write_text(json.dumps(out,indent=1,default=str)+'\n')
    print(tag,first.n,fetch.entries,out['aggregate'],flush=True)
    raise Finished()
h._assemble=audit
sys.argv=['job.py','operator-only-'+tag,str(tol),str(gate)]
try:runpy.run_path(str(base/'job.py'),run_name='__main__')
except Finished: pass
