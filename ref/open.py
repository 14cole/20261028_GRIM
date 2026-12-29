"""Open review tests. Closed form normal PEC slab and analytic pure recipes."""
import json, numpy as np
from scipy.optimize import root
k=2*np.pi*9.37*.0254*.085/.299792458
def z(e):return 1j*np.tan(k*np.sqrt(e))/np.sqrt(e)
def fun(v):
 x=z(complex(*v))-1
 return [x.real,x.imag]
E=complex(*root(fun,[14,-5]).x)
def mix(x):return 1.5+x*(E-1.5)
def val(x):
 y=z(mix(x))
 return 20*np.log10(abs((y-1)/(y+1)))
assert val(1)<-130
for x in [0,.5,.75,1]:print(x,val(x))
# narrow resonance between samples and outside measured band
f=np.linspace(8,12,401)
out=dict(e=[E.real,E.imag],d=.085,f=9.37,recipe={'seed_independent':'True if README claim holds, vary seeds 1301..1324 with initial x=.5','upper':'x=1 should meet -20 dB if whole range and endpoints covered','db':{x:val(x) for x in [0,.5,.75,1]}},causal='All finite Lorentz models with positive damping, including a weak narrow one and stronger high-side out-of-band one, are causal.',files='Out-of-order lossless records should reorder or reject. Duplicates, short rows, truncation, corrupt scores or nonfinite fields should be rejected. Roundtrip unchanged files.')
json.dump(out,open('cases/open.json','w'),indent=1)
np.savez('cases/open.npz',f=f,medium=np.array([1+s/(1-(f/w)**2+1j*h*f/w**2) for s,w,h in [(1.7,12.002,.0004),(.000001,9.975,.0001),(.0001,10.005,.0001)]]))
