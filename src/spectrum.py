"""Research-only observation synthesis for long bistatic grids. No changes to incident angles."""
import math
import numpy as np
from ghost_backend.twod.assembly import kernels as K
from ghost_backend.execution.metrics import timed_stage
direct=K.farfield.__wrapped__
trace=[]

def width(z):
    """Odd number of directions. Leave one harmonic for the normal derivative."""
    if not 0 <= z <= 64:return None
    if z==0:return 7
    for m in range(max(2,math.ceil(z)),129):
        logb=m*math.log(z/2)-math.lgamma(m+1)-math.log1p(-z/(2*(m+1)))
        if logb+math.log(4)<math.log(1e-18):return 2*m+1
    return None

def synth(signal,theta):
    # FFT evaluates angular coefficients. Tile evaluation on arbitrary requested angles.
    nr,m=signal.shape
    coeff=np.fft.fft(signal,axis=1)/m
    h=np.rint(np.fft.fftfreq(m)*m)
    a=np.asarray(theta,float).ravel()
    out=np.empty((nr,len(a)),complex)
    step=max(1,65536//max(m,nr))
    for j in range(0,len(a),step):
        sl=slice(j,j+step)
        out[:,sl]=coeff@np.exp((1j*h[:,None])*np.deg2rad(a[sl]))
    return out

@timed_stage('far_field')
def spectral(mesh,density,k_air,observation_angles_deg,potential,order=8,
             element_mask=None,projection='matched',prepared_projection=None):
    def fallback():
        return direct(mesh,density,k_air,observation_angles_deg,potential,order,element_mask,projection,prepared_projection)
    if projection!='grid' or prepared_projection is None:return fallback()
    obs=np.asarray(observation_angles_deg,float).ravel()
    if len(obs)<192 or len(mesh.elements)<128 or not np.all(np.isfinite(obs)) or abs(obs).max()>720:return fallback()
    plan=prepared_projection
    key,arrays=plan.arrays(mesh,k_air,K.directions(obs),element_mask)
    ids,centers,edges,_,_=arrays
    if len(ids)<128:return fallback()
    # Keep the origin of the native phase. Bound every point on every straight segment.
    z=abs(float(k_air))*max(np.linalg.norm(centers+edges*.5,axis=1).max(),np.linalg.norm(centers-edges*.5,axis=1).max())
    m=width(z)
    if m is None or 4*m>len(obs):return fallback()
    small=np.arange(m)*(360./m)
    # No second cache. Project only on this shorter grid.
    a=direct(mesh,density,k_air,small,potential,order,element_mask,'grid',None)
    trace.append([len(obs),m,float(z),len(ids),potential])
    return synth(a,obs)
