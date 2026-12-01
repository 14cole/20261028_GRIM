"""Exercise the actual patched source on rotated, translated, reversed and mixed panel batches."""
from pathlib import Path
import json,os,sys
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(os.environ['GRIM_ROOT']).resolve()/'tools/GHOST'))
sys.path.insert(0,str(root.parent/'guard'))
from reference import full_reference
from ghost_backend.twod.assembly.thin_gap import thin_gap_moments

def geom(x):
    delta=x[1]-x[0]
    n=np.array([delta[1],-delta[0]])/np.linalg.norm(delta)
    return x[0],x[1],n

names=[];obs=[];src=[]
for idx,(angle,off,dx,h) in enumerate([(17,.006,.23,0.),(131,.04,.14,2e-16),(63,.1,.08,3e-11),
                                     (219,2.,.042,7.e-6),(313,-.3,.18,8e-6),(43.,.02,.19,1e-3)]):
    theta=np.deg2rad(angle);v=.001*np.array([np.cos(theta),np.sin(theta)]);n=np.array([-v[1],v[0]])
    o=np.array([off,-off/3])
    for flip in (False,True):
        y=np.asarray([o,o+v]);x=np.asarray([o+(1+dx)*v+h*n,o+(1.6+dx)*v+(1.3*h)*n])
        if flip:y=y[::-1];x=x[::-1]
        names.append(f'{idx}-{int(flip)}');obs.append(geom(x));src.append(geom(y))
o=tuple(map(np.stack,zip(*obs)));s=tuple(map(np.stack,zip(*src)))
rows=[]; banks={}
for derivative in (False,True):
 for k in (81.,126.2-4.2j):
    label=f'{int(derivative)}-{k}'
    actual=thin_gap_moments(o,s,k,derivative,True,True,degree=3)
    banks[label+'got']=actual
    refs=[]
    for i,(oo,ss) in enumerate(zip(obs,src)):
        d={prefix+tail:val[None,:] for prefix,part in [('o',oo),('s',ss)] for tail,val in zip(('p0','p1','n'),part)}
        d.update(k=k,obs_normal_deriv=derivative,degree=3)
        a=full_reference(d,128);b=full_reference(d,256);refs.append(b)
        err=np.linalg.norm((actual[i]-b).reshape(2,-1),axis=1)
        ctrl=np.linalg.norm((a-b).reshape(2,-1),axis=1)
        floor=1e-9*np.maximum(np.linalg.norm(b.reshape(2,-1),axis=1),np.finfo(float).eps)
        rows.append(dict(case=names[i],derivative=derivative,k=str(k),error_over_allowance=(err/floor).tolist(),ref_spread_over_allowance=(ctrl/floor).tolist()))
    banks[label+'ref']=refs
np.savez_compressed(root/'results/frames.npz',**banks)
(root/'results/frames.json').write_text(json.dumps(rows,indent=2)+'\n')
print('pairwise S/K max discrepancy relative to requested allowance',np.max([r['error_over_allowance'] for r in rows],axis=0))
print('reference spreads',np.max([r['ref_spread_over_allowance'] for r in rows],axis=0))
