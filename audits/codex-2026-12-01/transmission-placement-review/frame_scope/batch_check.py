"""Validate the largest main/all difference in the mixed batch with the unsplit kernel."""
import json
import numpy as np
from trial import HERE
from reference import full_reference
r=HERE/'results'
fields={m:np.load(r/(m+'-batch.npz'))['moments'] for m in ('main','v1','all')}
g=np.load(r/'all-batch.npz');norm=lambda x:np.linalg.norm(x.reshape(len(x),2,-1),axis=2)
base=fields['all'];rel=norm(fields['main']-base)/np.maximum(norm(base),np.finfo(float).eps)
i=int(np.argmax(rel[:,1])); z={p+n:g[t][j,i][None,:] for p,t in (('o','obs'),('s','src')) for j,n in enumerate(('p0','p1','n'))};z.update(k=81.,obs_normal_deriv=True,degree=3)
refs={q:full_reference(z,q) for q in (128,256)};ref=refs[256];n=lambda a:np.linalg.norm(a.reshape(2,-1),axis=1)
r0=n(ref);scale=np.maximum(r0,np.finfo(float).eps);d={m:(n(f[i]-ref)/scale).tolist() for m,f in fields.items()}
rec=dict(index=i,norm=r0.tolist(),floor=np.finfo(float).eps,direct_spread=(n(refs[128]-ref)/scale).tolist(),relative_errors=d)
np.savez_compressed(r/'batch-reference.npz',**{str(k):v for k,v in refs.items()},**z)
(r/'batch-reference.json').write_text(json.dumps(rec,indent=2)+'\n');print(rec)
