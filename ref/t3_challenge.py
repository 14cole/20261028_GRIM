"""Additional predictions after isolating light-speed mismatch."""
from t3_follow import cf,pair,mref
import numpy as np, json
from pathlib import Path
data={'cancel':{},'mix':{},'kk':{}}
d=cf/(4*10e9*.0254)
A=[(d/4,16,1),(d,1,1)]
for n in (10,11,12,13,14,15):
    data['cancel'][n]=pair(10.,A*n+A[::-1]*n+[(0,430.,1),(d,1,1)])
E=complex(json.loads(Path('cases/t3.json').read_text())['mix']['3'][4])
for n in range(3,6):
    for loss in (1e3,1e5,1e7):
        v=[2-.05j,24-.3j,4-loss*1j,4-.3j,3-.7j][:n]
        p=np.array(v[:3])
        w=np.linalg.solve(np.stack([np.ones_like(p.real),p.real,p.imag]),[1,E.real,E.imag]).tolist()+[0]*(n-3)
        assert min(w)>=0 and abs(mref(9.7,[(.108,np.dot(v,w),1)]))<1e-12
        data['mix'][str(n)+'-'+str(loss)]=[9.7,.108,w,v,E,'linear PEC, -50 dB feasible']
for n in (7,13,23,67,401):
    for f0 in (9.01,10.125,11.9,12.002,14.3):
        for width in (.0004,.05):
            f=np.linspace(8,12,n)
            e=1+.65/(1-(f/f0)**2+1j*width*f/f0)
            assert np.all(e.imag<0)
            data['kk'][str((n,f0,width))]=[f.tolist(),e.tolist(),'passive single Lorentz, poles in upper half-plane, causal']
Path('cases/t3_challenge.json').write_text(json.dumps(data,default=str,indent=1))
