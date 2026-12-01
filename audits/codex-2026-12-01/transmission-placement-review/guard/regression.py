"""Bounded regression for the exact held block, difficult controls and orientation/scale checks."""
import argparse, json, os
from pathlib import Path
import numpy as np
from blocks import evaluate, full_reference,make_z
from ghost_backend.twod.assembly.native import near
p=argparse.ArgumentParser();p.add_argument('--method',choices=['stock','compensated'],default='compensated');p.add_argument('--python-kernels',action='store_true');p.add_argument('--output',type=Path)
args=p.parse_args()
if args.python_kernels:
    os.environ['GHOST_NATIVE_NEAR']='0'
    near.available=lambda:False
    near.thin_contract=lambda *a:None
base=Path(__file__).resolve().parent
z=dict(np.load(base/'results/stock-5-8-pair.npz'))
# Depth two is sufficient with an accurate affine frame and also bounds the failure on stock.
v=evaluate(args.method,z,2)
with np.load(base/'results/ref-pair.npz') as f: ref=f['512']
def measure(v,ref):
    norm=lambda x:np.linalg.norm(x.reshape(2,-1),axis=1)
    return (norm(v-ref)/np.maximum(np.finfo(float).eps,norm(ref))).tolist()
first=measure(v,ref)
assert max(first)<1e-9,first
rows=[]
for theta,shift,sw,forward,deg,k in [
    (0.,[0.,0.],False,False,1,62.87535065855),
    (.36,[.22,-.19],True,True,2,106.1-2.9j),
    (-.93,[.0301,.01],True,False,3,64.3),
    (1.21,[.35,.71],False,True,3,106.1-2.9j),
    (0.,[0.,0.],False,True,3,complex(z['k']))]:
    rot=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
    x,y=[np.stack([z[p+'p0'][0],z[p+'p1'][0]])@rot.T+shift for p in ('o','s')]
    if sw:x,y=y[::-1],x
    t=make_z(x,y,k,forward);t['degree']=deg
    v=evaluate(args.method,t,7);hi=full_reference(t,256);lo=full_reference(t,128)
    dif=measure(v,hi);spread=measure(lo,hi)
    assert max(dif)<1e-9 and max(spread)<1e-9,(theta,dif,spread)
    rows.append(dict(theta=theta,shift=shift,swapped=sw,obs_normal_deriv=forward,degree=deg,k=str(k),difference=dif,refinement=spread))
# Collinear, disjoint, genuinely unresolved pole across a narrow gap on the interior of the outer interval.
L=.001;h=4.11e-14
hard=make_z(np.array([[-.346591*L,h],[.489321*L,h]]),np.array([[0.,0.],[L,0.]]),1e-6,True)
try:evaluate(args.method,hard,24)
except FloatingPointError as e: rejection=str(e)
else:raise AssertionError('The 24-level unresolved gap was allowed.')
rec=dict(method=args.method,python_kernels=args.python_kernels,witness_error=first,transforms=rows,hard_refusal=rejection)
if args.output:args.output.write_text(json.dumps(rec,indent=2)+'\n')
print(json.dumps(rec)[:250])
