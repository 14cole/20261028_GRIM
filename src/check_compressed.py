"""Linux diagnostic. Capture all returned columns, then independently reassemble for dense evaluation."""
import sys,os,json,tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from compare import metrics, CASES, require
import numpy as np
import worker

def run(root,name,arm):
    sys.path.insert(0,str(root))
    from ghost_backend.linalg import sweep
    original=sweep.solve
    saved=[]
    scores=[]
    def capture(factor,rhs,*args,**kwargs):
        b=rhs.copy()
        x=original(factor,rhs,*args,**kwargs)
        saved.append((b,x.copy()))
        return x
    def audit(factor,rhs,*args,**kwargs):
        b,x=saved[len(scores)]
        np.testing.assert_allclose(rhs,b,atol=0.,rtol=1e-13)
        residual=rhs-factor.a@x
        p,e=factor.backward_errors_by_column(x,rhs,residual)
        scores.append(dict(cols=x.shape[1],physical=float(max(p)),equilibrated=float(max(e)),
                           failed=int(np.count_nonzero((p>1e-12)|(e>1e-12)))))
        return factor.solve(rhs)
    os.environ.update(GHOST_2D_MIRROR_LU='0',GHOST_HMATRIX_COMPACT_SAMPLING=str(int(arm=='D')))
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)/'fields.json'
        def measure(f,method):
            with patch.object(sweep,'solve',f):
                worker.main(root,name,CASES[name],method,1,out)
            return json.loads(out.read_bytes())
        candidate=measure(capture,'compressed')
        ref=measure(audit,'dense')
    require(sum(u['cols'] for u in scores)==722 and len(scores)==len(saved),'missing columns')
    return dict(arm=arm,case=name,n=candidate['unknowns'],backend=candidate['backend'],gate=candidate['gate'],
         cond=candidate['cond'],operators=candidate['operators'],irank=candidate['irank'],
         field_sha=candidate['field_sha'],dense_sha=ref['field_sha'],**metrics(candidate,ref),batches=scores)
if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),*sys.argv[2:]),allow_nan=False))
