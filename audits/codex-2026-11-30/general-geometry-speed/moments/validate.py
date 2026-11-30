"""Check the basis integrals with an independent 350-point element integration and native quadrature."""
import json,sys,time
from pathlib import Path
import numpy as np
from scipy.special import roots_legendre
from scipy.interpolate import BarycentricInterpolator
from trial import analytic
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'tools/GHOST'))
from ghost_backend.twod.basis import plane_wave_moments
rng=np.random.default_rng(12344)
u=np.r_[0.,-1e-14,1e-14, -.01,.01,-1.5-1e-13,-1.5,-1.5+1e-13,1.5-1e-13,1.5,1.5+1e-13,
         -120.,120.,rng.uniform(-120,120,223),rng.uniform(-1.5,1.5,223)]
phase=rng.uniform(-20,20,len(u));length=np.ones(len(u))
centers=np.c_[phase,np.zeros_like(phase)]
edges=np.c_[2*u,np.zeros_like(phase)]
dirs=np.array([[1.,0.],[-1.,0.],[0.,1.]])
q,w=roots_legendre(350);t=(q+1)*.5
rows=[]
for degree in (1,2,3):
    x=np.array([0.,1.,*list(np.arange(1,degree)/degree)])
    polys=BarycentricInterpolator(x,np.eye(degree+1),axis=0)(t)
    ref=np.empty((len(u),degree+1,3),complex)
    for i,v in enumerate(u):
        g=np.exp(1j*(phase[i]+q*v))
        ref[i,:,0]=g@(polys*(w/2)[:,None]);ref[i,:,1]=ref[i,:,0].conj()
        ref[i,:,2]=(w/2)@polys
    native=plane_wave_moments(centers,edges,length,1.,dirs,degree)
    trial=analytic(centers,edges,length,1.,dirs,degree)
    er=float(np.max(abs(trial-ref)));delta=float(np.max(abs(trial-native)))
    assert er<2e-13 and delta<2e-13
    rows.append(dict(degree=degree,normalized_vs_independent=er,vs_original=delta))
# Preserve original oversized-element error.
for fn in (plane_wave_moments,analytic):
    try: fn(centers[:1],np.array([[310.,0.]]),length[:1],1.,dirs,3)
    except ValueError: pass
    else: raise AssertionError('element size guard did not trigger')
Path('validation.json').write_text(json.dumps(rows,indent=2)+'\n')
print(rows)
