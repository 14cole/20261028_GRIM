"""tmm uses exp(-i omega t). Convert to tangential E both polarizations."""
import tmm, numpy as np, json
r=np.random.default_rng(934788)
cases=[]
for n in [1,2,5,11,17]:
 for a in [0,16.3,48.7,73.2,86.4]:
  for pol in 'sp':
   for _ in range(6):
    layers=np.c_[r.uniform(.0004,.33,n),r.uniform(1.01,24,n),-r.uniform(.0001,2.1,n)]
    f=r.uniform(1.1,29)
    t,e,l=layers.T
    index=np.sqrt(e-1j*l)
    m=tmm.coh_tmm(pol,np.r_[1,index,1],np.r_[np.inf,t*.0254,np.inf],np.deg2rad(a),.299792458/f)
    R=m['r'].conjugate()*(1 if pol=='s' else -1)
    T=m['t'].conjugate()
    if n==1 and a==0:
     x=(1-index[0].conjugate())/(1+index[0].conjugate())
     h=np.exp(-4j*np.pi*index[0].conjugate()*t[0]*.0254*f/.299792458)
     assert abs(R-x*(1-h)/(1-x*x*h))<1e-12
    cases.append([layers.tolist(),f,a,'te' if pol=='s' else 'tm',R.real,R.imag,T.real,T.imag,1-m['R']-m['T']])
json.dump(cases,open('cases/t5.json','w'))
