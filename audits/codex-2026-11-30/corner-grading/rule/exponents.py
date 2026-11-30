"""Independent angular-sector controls for constant, real, positive material coefficients."""
from pathlib import Path
import json, math
import numpy as np
from scipy.optimize import brentq
from study import geometry

def transfer(lam, angles, inverse_materials):
    matrix=np.eye(2)
    for angle,a in zip(angles,inverse_materials,strict=True):
        v=lam*math.radians(angle)
        c,s=math.cos(v),math.sin(v)
        matrix=np.array([[c,s/a],[-a*s,c]])@matrix
    return matrix

def first_singular(angles, coeffs, bc):
    if bc=='periodic' and len(set(coeffs))==1:
        return 1.
    def residual(nu):
        m=transfer(nu,angles,coeffs)
        if bc=='Dirichlet':return m[0,1]
        if bc=='Neumann':return m[1,0]
        return np.trace(m)-2
    values=np.linspace(0.00001,1.,4001)
    lo=values[0];old=residual(lo)
    for hi in values[1:]:
        value=residual(hi)
        if value*old<0:
            return float(brentq(residual,lo,hi))
        if abs(value)<1e-12:
            return hi
        lo,old=hi,value
    return 1.

out={}
for angle in (35,85,135):
    details=geometry(angle,8,.45,2,'all',0,4.2)[2]
    analytic=np.asarray(details['lambda_local'])
    # For the simple closed PEC, separately test the Dirichlet and Neumann equations.
    for bc in ('Dirichlet','Neumann'):
        for alpha,lam in zip(details['shape_angles_deg'],analytic):
            assert abs(first_singular([360-alpha],[1.],bc)-lam)<1.e-10
    out[f'kite_{angle}']={k:v for k,v in details.items() if k in ('shape_angles_deg','lambda_local')}
out['open_PEC_end_lambda']=first_singular([360.],[1.],'Dirichlet')
out['flat_transparent_vertex_lambda']=first_singular([180.,180.],[1.,1.],'periodic')
out['dielectric_right_angle_eps4_mu1']={'TE':first_singular([90.,270.],[.25,1.],'periodic'),'TM':first_singular([90.,270.],[1.,1.],'periodic')}
out['conducting_walls_total_270deg_with_90deg_dielectric_eps4']={'TE':first_singular([90.,180.],[.25,1.],'Neumann'),'TM':first_singular([90.,180.],[1.,1.],'Dirichlet')}
print(json.dumps(out,indent=2))
