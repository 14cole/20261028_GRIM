"""Bounded assembly trace: record every adaptive level, abort before expensive growth."""
import json,os,runpy,sys
from pathlib import Path
import numpy as np
script=Path(__file__).resolve().parent
checkout=Path(sys.argv[1]).resolve();sys.path.insert(0,str(checkout/'tools/GHOST'))
from ghost_backend.twod import operators as op
code=op._integrate_linear_pairs_adaptive_sk_batched.__code__
import inspect
lines,start=inspect.getsourcelines(op._integrate_linear_pairs_adaptive_sk_batched)
line=start+next(i for i,v in enumerate(lines) if 'if np.any(refine) and depth' in v)
out=Path(sys.argv[5]).with_suffix('.levels.jsonl')
def trace(frame,event,arg):
    if frame.f_code is not code:return
    if event=='line' and frame.f_lineno==line:
        f=frame.f_locals
        ids=np.flatnonzero(f['refine']); groups=np.unique(f['pair'][ids],return_counts=True)
        rows=[]
        for group,count in zip(*groups):
            t=np.flatnonzero(f['pair']==group)
            i=t[np.argmax(f['error'][t])]
            es=f['relative_errors'](f['coarse_s'][i:i+1],f['child_s'][i:i+1],f['pair'][i:i+1])[0] if f['want_s'] else 0
            ek=f['relative_errors'](f['coarse_k'][i:i+1],f['child_k'][i:i+1],f['pair'][i:i+1])[0] if f['want_k'] else 0
            o,s=f['obs_elems'][group],f['src_elems'][group]
            rows.append(dict(o=o.panel_index,s=s.panel_index,refining=int(count),err_s=es,err_k=ek,norm_k=np.linalg.norm(f['coarse_k'][i]), on=o.normal.tolist(),sn=s.normal.tolist(),tangent_o=o.tangent.tolist(),tangent_s=s.tangent.tolist(),endpoints=np.array([o.p0,o.p1,s.p0,s.p1]).tolist()))
        row=dict(depth=f['depth'],deriv_obs=f['obs_normal_deriv'],n=len(f['pair']),refine=len(ids),pairs=rows,order=f['order'])
        with out.open('a') as h: h.write(json.dumps(row)+'\n')
        if row['depth']>=4 and len(ids)>30:raise RuntimeError('diagnostic work bound')
    return trace
sys.settrace(trace)
runpy.run_path(str(script/'run.py'),run_name='__main__')
