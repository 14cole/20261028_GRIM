"""External PEC-cylinder series and refinement, including interior resonances."""
import json
from pathlib import Path
from unittest.mock import patch
from scipy.special import jn_zeros, jnp_zeros, h2vp, hankel2, jv, jvp
from sweeps import solver, np, automatic_options
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver as api
from ghost_backend.execution.options import option

radius=.10
unit=299792458.0/(2*np.pi*radius*1e9)
freq=[1.,unit*jn_zeros(0,1)[0],unit*jnp_zeros(1,1)[0],2.1,3.6]
def exact(f):
    x=f/unit
    m=np.arange(-40,41)
    # Outgoing H^(2) with zero normal derivative (TE) or zero value (TM).
    scattering=-np.array([jvp(m,x)/h2vp(m,x),jv(m,x)/hankel2(m,x)])
    return -4j*np.sum(scattering*(-1.)**m,axis=1)
def cylinder(n):
    t=-2*np.pi*np.arange(n)/n
    v=radius*np.column_stack([np.cos(t),np.sin(t)])
    segments=[' '.join(f'{x:.16g}' for x in np.r_[p,q]) for p,q in zip(v,np.roll(v,-1,axis=0))]
    lines=['Title: PEC','Segment: body','properties: 2 1 0 0 0',*segments,'IBCS_Resistances:','','Dielectrics:','']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines)))
ref=np.array([exact(f) for f in freq])[:,None,:]
original=api.solve_monostatic_rcs_2d_single_polarization
data=[]
for n in (128,256):
    methods=[]
    for mode in ('dense','automatic','failed'):
        hit=[]
        def inject(**kw):
            if mode=='failed' and kw['frequencies_ghz']==[freq[-1]] and kw['polarization']=='TM' and not hit:
                hit.append(option('factorization'))
                raise np.linalg.LinAlgError('trigger one retry')
            return original(**kw)
        opts=dict(automatic_options(3.),assembly_threads=1,blas_threads=1,mesh_strategy='global')
        if mode=='dense':opts.update(factorization='dense',rhs_compression='off')
        with patch.object(api,'solve_monostatic_rcs_2d_single_polarization',inject):
            res=solver(cylinder(n),freq,list(range(361)),geometry_units='meters',execution_options=opts,strict_quality_gate=True,compute_condition_number=True)
        assert res['metadata']['quality_gate']['passed']
        a=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in res['samples']]).reshape(len(freq),361,2)
        if mode=='dense':base=a
        if mode=='failed':assert hit
        error=np.max(abs(a/ref-1),axis=1)
        delta=np.max(abs(a-base)/np.max(abs(base),axis=1,keepdims=True),axis=1)
        print(n,mode,error.max(),delta.max(),flush=True)
        methods.append(dict(mode=mode,injected=hit,vs_series=error.tolist(),vs_dense=delta.tolist()))
    data.append(dict(panels=n,methods=methods))
Path('tables/physical.json').write_text(json.dumps(dict(frequencies=freq,runs=data)))
