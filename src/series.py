"""External cylindrical scattering coefficients. No fitted offset or phase normalization."""
import json,os
import numpy as np
from pathlib import Path
from scipy.special import jv,jvp,hankel2,h2vp,jn_zeros,jnp_zeros
from run import solver, automatic_options
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry

def analytic(x,eps,mu,nmax=44):
    # e^(+i wt), exterior outgoing H^(2), monostatic angle pi.
    m=np.arange(-nmax,nmax+1)
    u,v=jv(m,x),jvp(m,x)
    a,b=hankel2(m,x),h2vp(m,x)
    if eps is None:
        coeffs=np.stack((-v/b,-u/a))
    else:
        ki=np.sqrt(eps*mu)
        ui=jv(m,x*ki)
        flux=ki*jvp(m,x*ki)/np.asarray([eps,mu])[:,None]
        coeffs=(u*flux-v*ui)/(b*ui-a*flux)
    return -4j*np.sum(coeffs*(-1.)**m,axis=1)

def circle(n,r,eps,mu):
    t=-2*np.pi*np.arange(n)/n
    v=r*np.column_stack((np.cos(t),np.sin(t)))
    panels=[' '.join('%.16g'%z for z in np.r_[p,q]) for p,q in zip(v,np.roll(v,-1,axis=0))]
    typ='2 1 0 0 0' if eps is None else '3 1 0 1 0'
    lines=['Title: cylindrical control','Segment: interface','properties: '+typ,*panels,
           'IBCS_Resistances:','','Dielectrics:']
    if eps is not None:lines.append(f'1 {eps.real} {eps.imag} {mu.real} {mu.imag}')
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines+[''])))

def solve(name,eps,mu):
    radius=.061
    scale=299792458./(2*np.pi*radius*1e9)
    freqs=[1.,float(scale*jn_zeros(0,1)[0]),float(scale*jnp_zeros(1,1)[0]),3.9]
    ref=np.asarray([analytic(f/scale,eps,mu) for f in freqs])[:,None,:]
    check=np.asarray([analytic(f/scale,eps,mu,64) for f in freqs])[:,None,:]
    assert np.allclose(check,ref,rtol=1e-13,atol=1e-14)
    rows=[]
    for n in [96,192,384]:
        opts=dict(automatic_options(4.),assembly_threads=1,blas_threads=1,mesh_strategy='global')
        out=solver(circle(n,radius,eps,mu),freqs,list(range(361)),geometry_units='meters',execution_options=opts,
            strict_quality_gate=True,compute_condition_number=True)
        assert out['metadata']['quality_gate']['passed']
        vals=np.array([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in out['samples']]).reshape(len(freqs),361,2)
        assert np.isfinite(vals).all()
        err=np.max(abs((vals-ref)/ref),axis=1)
        row=dict(n=n,errors=err.tolist(),peak=float(err.max()),db=float(abs(20*np.log10(abs(vals/ref))).max()),
                 phase=float(abs(np.angle(vals/ref,deg=True)).max()))
        rows.append(row)
        print(name,n,row['peak'],flush=True)
    return dict(case=name,frequencies=freqs,rows=rows,orders=[float(np.log2(a['peak']/b['peak'])) for a,b in zip(rows,rows[1:])])

if __name__=='__main__':
    results=[solve('pec',None,None),solve('magnet',3.8-.12j,1.42-.08j)]
    Path('tables/series.json').write_text(json.dumps(results,allow_nan=False)+'\n')
