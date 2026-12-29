"""Finer pole verification and use of recovered material at a different thickness."""
import numpy as np, json
from pathlib import Path
from t3_follow import recurrence,cf,zf
from t3 import refl,mref,Z0
more=json.loads(Path('cases/t3_follow.json').read_text())
for tag,(lo,hi,(f,l,r,rc)) in more['mirror'].items():
    if not tag.startswith('5-'):continue
    l=[(d,complex(e),m) for d,e,m in l]
    x=np.unique(np.r_[np.linspace(lo,hi,25001),10.,10+np.outer([1,-1],np.geomspace(1e-10,.04,20001)).ravel()])
    g=refl(x,l)
    for i in (0,100,27501,32500,32501):
        assert abs(g[i]-recurrence(float(x[i]),l))<1e-6
    np.savez_compressed('out/t3_poles'+tag+'.npz',f=x,g=g)
D=np.load('cases/t3_lorentz0.24.npz')
f,e=D['f'],D['e']
g=refl(f,[(0,Z0,1),(.24*.81,e,e)])
for i in (0,100,200):
    assert abs(g[i]-mref(float(f[i]),[(0,Z0,1),(.24*.81,e[i],e[i])]))<1e-13
np.savez('cases/t3_use.npz',f=f,g=g)
f=np.linspace(8.,12.,4001)
e=1+.65/(1-(f/12.002)**2+1j*.0004*f/12.002)
np.savez('cases/t3_kk_finer.npz',f=f,e=e,expected='causal')
