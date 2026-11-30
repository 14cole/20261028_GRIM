"""Locate f*: lowest interior Dirichlet mode of the outer contour at the air wavenumber (sigma_min of the second-kind Nystrom operator 1/2 - D, singular exactly there)."""
import sys, json, numpy as np
sys.path.insert(0,'../methods-survey'); sys.path.insert(0,'../precision-review')
import fx
from nystrom_pec import Bodies
from scipy.optimize import minimize_scalar
import t1_fixture as f
poly=np.array(f.O)
def smin(g,order=6,depth=6):
    b=Bodies([poly],g,order,depth); sw=np.sqrt(b.w)
    return float(np.linalg.svd(sw[:,None]*(0.5*np.eye(len(sw))-b.D)/sw[None,:],compute_uv=False)[-1])
gs=np.arange(2.6,5.01,0.05); v=[smin(g) for g in gs]; print(np.round(v,4))
i=int(np.argmin(v[:])); cands=[j for j in range(1,len(v)-1) if v[j]<v[j-1] and v[j]<v[j+1]]
j=min(cands,key=lambda c:v[c]);  # deepest dip (a shallow non-resonant dip near 3.0 GHz is ignored)
r=minimize_scalar(smin,bracket=(gs[j-1],gs[j],gs[j+1]),tol=1e-10)
r2=minimize_scalar(lambda g:smin(g,8,10),bounds=(r.x-2e-3,r.x+2e-3),method='bounded',options={'xatol':1e-9})
out={'scan_ghz':gs.tolist(),'sigma_min':v,'fstar_6_6':r.x,'fstar_8_10':r2.x,'sigma_at_fstar':r2.fun}
json.dump(out,open('results/t1_fstar.json','w'),indent=1); print(r.x,r2.x,r2.fun,[gs[c] for c in cands])
