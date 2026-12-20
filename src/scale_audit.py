"""Repeat a native cell and reconstruct a baseline dense reference in a separate process."""
from pathlib import Path
from unittest.mock import patch
import os, sys, subprocess, tempfile, json
import numpy as np
from scale import call, cases
from validate import compare

def cell(task,case,n,folder):
    root=Path(os.environ['G']).resolve()
    from ghost_backend.linalg import sweep
    old=sweep.solve
    checks=[]
    def traced(factor,b,*a,**kw):
        path=folder/(str(len(checks))+'.npz')
        if task=='native':
            before=b.copy()
            x=old(factor,b,*a,**kw)
            np.savez(path,x=x,b=before)
            checks.append(x.shape[1])
            return x
        with np.load(path) as cap:
            np.testing.assert_allclose(cap['b'],b,rtol=1e-13,atol=0.)
            x=cap['x']
            ph,eq=factor.backward_errors_by_column(x,b,b-factor.a@x)
            checks.append(dict(physical=float(max(ph)),equilibrated=float(max(eq)),
                               misses=int(((ph>1e-12)|(eq>1e-12)).sum()),cols=x.shape[1]))
        return factor.solve(b)
    with patch.object(sweep,'solve',traced):
        r=call(root,case,n,folder/(task+'.json'),cases[case][1] if task=='native' else 'dense')
    if task=='dense':
        z=json.loads((folder/'native.json').read_text())
        assert r['input_sha']==z['input_sha'] and r['unknowns']==z['unknowns']
        def fields(q):return np.array(q['values']).view(np.complex128)
        result=dict(case=case,multiplier=n,n=z['unknowns'],gate=z['gate'] and r['gate'],checks=checks,
                    dense_sha=r['field_sha'],field_sha=z['field_sha'],errors=compare(fields(z),fields(r)))
        Path('tables',f'operator-{case}-{n}.json').write_text(json.dumps(result,allow_nan=False)+'\n')
        print(case,n,result['errors']['field'],sum(q['misses'] for q in checks),flush=True)

if __name__=='__main__':
    if len(sys.argv)>1:cell(sys.argv[1],sys.argv[2],int(sys.argv[3]),Path(sys.argv[4]))
    else:
        for n in (1,2):
            for case in cases:
                with tempfile.TemporaryDirectory() as d:
                    for mode in ('native','dense'):
                        g=os.environ['CANDIDATE' if mode=='native' else 'G']
                        env=dict(os.environ,G=g,PYTHONPATH=g+os.pathsep+str(Path(__file__).resolve().parent))
                        subprocess.run([sys.executable,'-B',__file__,mode,case,str(n),d],env=env,check=True)
