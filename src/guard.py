"""Second experimental variant. Restrict synthesis to sufficiently complete angular coverage."""
import numpy as np
from ghost_backend.twod.assembly import kernels as K
from ghost_backend.execution.metrics import timed_stage
import spectrum as sp

def allows(obs,m):
    if m is None or len(obs)<max(192,4*m):return False
    if not np.isfinite(obs).all() or np.max(abs(obs))>720:return False
    a=np.sort(np.remainder(np.asarray(obs,float),360.))
    gap=max(np.diff(a).max(),a[0]+360-a[-1])
    return np.deg2rad(gap)*(m//2)<=1.

@timed_stage('far_field')
def guarded(mesh,density,k_air,observation_angles_deg,potential,order=8,
            element_mask=None,projection='matched',prepared_projection=None):
    args=(mesh,density,k_air,observation_angles_deg,potential,order,element_mask,projection,prepared_projection)
    if projection!='grid' or prepared_projection is None or len(mesh.elements)<128:return sp.direct(*args)
    obs=np.asarray(observation_angles_deg,float).ravel()
    if len(obs)<192 or not np.all(np.isfinite(obs)) or abs(obs).max()>720:return sp.direct(*args)
    _,arrays=prepared_projection.arrays(mesh,k_air,K.directions(obs),element_mask)
    ids,c,e,_,_=arrays
    if len(ids)<128:return sp.direct(*args)
    z=abs(float(k_air))*max(np.linalg.norm(c+e*.5,axis=1).max(),np.linalg.norm(c-e*.5,axis=1).max())
    m=sp.width(z)
    if not allows(obs,m):return sp.direct(*args)
    small=np.arange(m)*(360./m)
    a=sp.direct(mesh,density,k_air,small,potential,order,element_mask,'grid',None)
    sp.trace.append([len(obs),m,float(z),len(ids),potential])
    return sp.synth(a,obs)
