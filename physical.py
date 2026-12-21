"""Direct cylindrical-wave checks. e^(+i omega t), outgoing H^(2), backscatter at pi."""
import sys,math,hashlib,json
from pathlib import Path
import numpy as np
from scipy.special import jv,jvp,hankel2,h2vp

RADIUS=.0825
FREQ=1.7
MATERIALS={'pec':None,'magnetic':(5.7-.14j,1.3-.04j)}

def exact(material,count):
    n=np.arange(-count,count+1)
    x=2*math.pi*FREQ*1e9*RADIUS/299792458.
    h,dh=hankel2(n,x),h2vp(n,x)
    j,dj=jv(n,x),jvp(n,x)
    if material is None:
        coef=np.stack([-dj/dh,-j/h])
    else:
        er,mr=material
        index=np.sqrt(er*mr)
        inside=jv(n,index*x)
        deriv=jvp(n,index*x)*index/np.array([er,mr])[:,None]
        coef=(j*deriv-dj*inside)/(dh*inside-h*deriv)
    return -4j*(coef@np.where(n%2,-1.,1.))

def polygon(n,material):
    from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
    ang=-np.arange(n)*(2*np.pi/n)
    v=np.stack((np.cos(ang),np.sin(ang)),axis=1)*RADIUS
    typ='2 1 0 0 0' if material is None else '3 1 0 1 0'
    text=['Title: G2D-0041 control','Segment: ring','properties: '+typ]
    for a,b in zip(v,np.roll(v,-1,axis=0)):
        text.append(' '.join(map(str,np.r_[a,b].tolist())))
    text.extend(['IBCS_Resistances:','','Dielectrics:'])
    if material is not None:
        er,mr=material
        text.append(f'1 {er.real} {er.imag} {mr.real} {mr.imag}')
    return build_geometry_snapshot(*parse_geometry('\n'.join(text+[''])))

def run(root):
    sys.path.insert(0,str(root))
    from ghost_backend.twod.solver import solve_monostatic_rcs_2d
    from ghost_backend.execution.options import automatic_options,execution_scope
    from ghost_backend.twod.samples import compact_samples
    results=[]
    for key,material in MATERIALS.items():
        ref=exact(material,40)
        np.testing.assert_allclose(ref,exact(material,60),rtol=1e-13,atol=1e-15)
        last=None
        for n in (192,384,768,1536):
            cap=.60 if key=='magnetic' and n==1536 else 3.
            opts=dict(automatic_options(cap),mesh_strategy='global',basis_order=1,
                      assembly_threads=1,blas_threads=1,angle_batch_size=256)
            with execution_scope(opts,limit_blas=True),compact_samples():
                data=solve_monostatic_rcs_2d(polygon(n,material),[FREQ],list(range(361)),geometry_units='meters',
                      strict_quality_gate=True,compute_condition_number=True)
            m=data['metadata']
            assert m['quality_gate']['passed'] and m['condition_est_max']<=1e6
            assert [(s['theta_inc_deg'],s['polarization']) for s in data['samples']]==[(j,p) for j in range(361) for p in ('VV','HH')]
            fields=np.array([complex(s['rcs_amp_real'],s['rcs_amp_imag']) for s in data['samples']]).reshape(361,2)
            assert np.isfinite(fields).all()
            err=np.max(abs((fields-ref)/ref),axis=0)
            ratios=fields/ref
            results.append(dict(case=key,sides=n,n=m['dense_largest_system'],cap=cap,
              backend=m['linear_backend'],peak_error=err.tolist(),
              db=float(abs(20*np.log10(abs(ratios))).max()),deg=float(abs(np.angle(ratios,deg=True)).max()),
              condition=m['condition_est_max'],order=(np.log2(last/err).tolist() if last is not None else None),
              fields=hashlib.sha256(fields.tobytes()).hexdigest()))
            print(key,n,results[-1]['backend'],err.tolist(),flush=True)
            last=err
    return results
if __name__=='__main__':
    data=run(Path(sys.argv[1]))
    with open(sys.argv[2],'x') as out:json.dump(data,out,allow_nan=False,indent=2)
