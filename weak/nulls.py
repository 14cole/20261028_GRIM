"""Adversarial supplemental sample. See NULLS.md. Pass 0, 1, or 2 for one disk."""
import sys,json
from reference import K,disk
from run import geometry,bor
import numpy as np
from functools import lru_cache
@lru_cache(maxsize=3)
def targets(case):
    radius,angle=case
    looks=np.unique(np.r_[np.arange(181)/2,np.round(angle+np.arange(-.3,.301,.01),2)])
    ref=np.array([np.sqrt(4*np.pi)*disk(radius,*params,theta=np.deg2rad(looks))[1]
               for params in [(10,12,520,13),(13,14,900,15),(16,18,1600,18)]])
    return looks,ref
def diagnostic(case,n,units='meters'):
    radius,angle=case
    looks,ref=targets(tuple(case))
    snap=geometry(dict(family='disk',n=n,points=[[0,0],[radius,0]]),units)
    c=bor(snap,[1.],looks.tolist(),units,workers=1)
    assert c['metadata']['mesh_convergence_certified']
    gate=c['metadata']['mesh_convergence']['polarizations']['HH']
    estimate=gate['estimated_published_complex_max_normalized']
    suggested=20*np.log10((1-10**(-3/20))/estimate)
    r=abs(ref[-1])
    pct=100*np.max(abs(ref[:-1]-ref[-1]),axis=0)/r
    samples=c['co_solved_samples']['HH']
    assert np.allclose([s['theta_inc_deg'] for s in samples],looks)
    g=np.sqrt([s['rcs_linear'] for s in samples])
    e=20*np.log10(g/r)
    depth=20*np.log10(r.max()/r)
    record=dict(radius=radius,n=n,units=units,max_ref_change_pct=pct.max(),suggested_db=suggested,
                measured_change_pct=100*gate['complex_max_normalized'],estimate_pct=100*estimate)
    assert pct.max()<=.5
    def row(j):
        return dict(angle=looks[j],depth=depth[j],error_db=e[j],ref_dbsm=20*np.log10(r[j]),
                    ghost_dbsm=20*np.log10(g[j]),magnitude_error_pct=100*abs(g[j]-r[j])/r.max(),
                    ref_change_pct=pct[j])
    record['worst']=row(np.argmax(abs(e)))
    record['worst_half_degree']=row(np.argmax(abs(e)*(looks%0.5==0)))
    if (abs(e)>3).any():record['first']=row(np.argmin(np.where(abs(e)>3,depth,np.inf)))
    return record
if __name__=='__main__':
    cases=json.load(open("nulls.json"))
    for i in (list(map(int,sys.argv[1:])) if len(sys.argv)>1 else range(len(cases))):
        for n,unit in [(0,'meters'),(-6,'meters'),(-40,'meters'),(0,'inches')]:
            try: print(json.dumps(diagnostic(cases[i],n,unit)),flush=True)
            except Exception as ex: print(json.dumps(dict(i=i,n=n,unit=unit,refused=str(ex))),flush=True)
