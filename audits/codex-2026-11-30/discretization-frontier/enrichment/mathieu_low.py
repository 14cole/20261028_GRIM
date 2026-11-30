"""Separation-of-variables control for one low-frequency screen."""
import json
from pathlib import Path
import numpy as np
from scipy import special
from methods import nodes

root=Path(__file__).resolve().parent
def solution(k,angles,modes):
    t=nodes(360)
    m=np.arange(modes)[:,None]
    q=(k/2)**2
    ce=special.mathieu_cem(m,q,np.rad2deg(t)[None,:])[0]
    incident=np.exp(1j*k*np.cos(t)[:,None]*np.cos(angles))
    c=-(ce@incident)/np.sum(ce**2,axis=1)[:,None]
    angular=special.mathieu_cem(m,q,np.rad2deg(angles+np.pi)[None,:])[0]
    def outgoing(mu):
        return special.mathieu_modcem1(m,q,mu)[0]+1j*special.mathieu_modcem2(m,q,mu)[0]
    def far(distance):
        mu=np.log(2*distance)
        radius=np.hypot(np.cosh(mu)*np.cos(angles),np.sinh(mu)*np.sin(angles))
        f=np.sum(c*angular*outgoing(mu)/outgoing(0.),axis=0)
        return f*np.sqrt(8*np.pi*k*radius)*np.exp(-1j*(k*radius+np.pi/4))
    radius=4096*k
    field=2*far(2*radius)-far(radius)
    return field,float(np.max(np.abs(ce.T@c+incident)))
angles=np.deg2rad(np.arange(180.))
data={}
for k in (8.,32.):
    f,residual=solution(k,angles,int(k+24))
    check,_=solution(k,angles,int(k+16))
    ref=np.load(root/f'results/k{int(k)}-reference-1.npz')['field']
    data[int(k)]={'boundary_reconstruction_error':residual,
                  'max_series_vs_product_relative_to_peak':float(max(abs(f-ref))/max(abs(ref))),
                  'series_truncation_relative_to_peak':float(max(abs(check-f))/max(abs(f))),
                  'accepted_as_reference':bool(residual < 1e-8)}
    np.savez_compressed(root/f'results/mathieu-k{int(k)}.npz',field=f,angles_rad=angles)
(root/'mathieu.json').write_text(json.dumps(data,indent=2)+'\n')
print(json.dumps(data,indent=2))
