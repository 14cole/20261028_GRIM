"""Transform a scalar PEC-backed spherical layer to a tensor shell with a known far field."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np

from fullwave import prism_laws,solve
from fullwave.materials import C0
from fullwave.topology import index,signed_volume
from orchestration.checks.full_wave.bodies import ball_mesh
from .prism_cases import LAYER,exact
from .prism_sweeps import pack
from .prisms import shell,solve as eliminate
from .tensor_cases import compare,directions
from .tensor_reference import pattern
from .metrics import report


CENTER = np.array([.031,-.013,.023])
CORE = .1
# GHz, physical thickness, virtual / physical thickness, angular shear.
CASES = {
    'plain':(1.5,.002,1.,0.),
    'short':(1.5,.002,.55,0.),
    'long':(1.5,.002,1.85,0.),
    'spin':(1.5,.002,1.,.68),
    'mix':(.87,.006,1.3,-.58),
    'band':(1.96,.003,.74,.47),
}
AXIS = np.array([2.,-1.,2.])/3.


def metric(x,top,scale,twist):
    """Pull back from y=Rot(twist*(r/top-1))*f(r)*x/r about AXIS."""
    p = x-CENTER
    r = np.linalg.norm(p,axis=1)[:,None,None]
    n = p[:,:,None]/r
    v = np.cross(AXIS,n[:,:,0])[:,:,None]
    f = top+scale*(r-top)
    a = f/r
    radial = n@n.transpose(0,2,1)
    # In the rotated basis the derivative is a(I-nn') + scale nn' + f theta' v n'.
    inv = (np.eye(3)-radial)/a+radial/scale-(twist*r/(scale*top))*(v@n.transpose(0,2,1))
    return (scale*a*a)*(inv@inv.transpose(0,2,1))


def material(name):
    _,d,scale,twist = CASES[name]
    def channel(z):
        return lambda x,g:z*metric(x,CORE+d,scale,twist)
    return dict(eps=channel(LAYER[0]),mu=channel(LAYER[1]))


def problem(name,mono):
    g,d,s,_ = CASES[name]
    az,el,tx = directions(mono)
    a,e = np.repeat(az,len(el)),np.tile(el,len(az))
    k = 2.*np.pi*g*1.e9/C0
    top = CORE+d
    radius = top-s*d
    layers = [(top,*LAYER)]
    coeff = exact.coefficients(radius,layers,k)
    y = pattern(coeff,k,a,e,tx,CENTER)
    if mono:
        from fullwave.files import frame
        ref = exact.sphere(radius,layers,g)*np.exp(2j*k*(frame(a,e)[0]@CENTER))
        np.testing.assert_allclose(y[:,:2],np.stack([ref,ref],1),atol=1.e-13)
    return k,(az,el,tx),y


def fixed(name,n,depth,mono,threads):
    """Fixed interfaces, exact shell volume and a local sparse Schur complement."""
    g,d,s,t = CASES[name]
    k,(az,el,tx),ref = problem(name,mono)
    m = index(ball_mesh(1.,n))
    m.points *= (4.*np.pi/(3.*signed_volume(m.triangles)))**(1./3.)
    dom = shell(np.array([m.points*r+CENTER for r in np.linspace(CORE,CORE+d,depth+1)]),m.faces)
    media = prism_laws.media_at({'coating':material(name)},'.',g)
    x,record = eliminate(dom,k,[media['coating']]*depth,np.repeat(az,len(el)),
                         np.tile(el,len(az)),tx,threads=threads)
    return x,record,ref


def automatic(name,quality,depth,mono,threads,plan=False):
    g,d,s,t = CASES[name]
    k,(az,el,tx),ref = problem(name,mono)
    obj = ball_mesh(CORE,3)+CENTER
    desc = dict(blocks={'*':dict(minus='pec',plus='air',
                                  layers=[dict(material='coating',thickness_m=d)])},
                materials={'coating':material(name)})
    out = solve(obj,[g],az,el,transmitter=tx,**desc,progress=None,plan=plan,
                options=dict(threads=threads,quality=quality,prism_intervals=depth))
    if plan:
        return None,out[0],ref
    return out.field.reshape(-1,4),out.diagnostics[0],ref


def run(name,mode,depth,mono,threads,plan):
    g,d,s,t = CASES[name]
    meta = dict(name=name,mode=mode,depth=depth,mono=mono,ghz=g,thickness=d,scale=s,twist=t)
    start,cpu = perf_counter(),process_time()
    try:
        if mode.isdigit():
            if plan:
                raise ValueError('Preflight is available for the public solver only')
            x,details,y = fixed(name,int(mode),depth,mono,threads)
        else:
            x,details,y = automatic(name,mode,depth,mono,threads,plan)
            if plan:
                return report('plan',start,**meta,details=details)
    except (ValueError,ArithmeticError,RuntimeError,MemoryError) as e:
        return report('refused',start,**meta,reason=str(e))
    assert x.shape==y.shape and np.isfinite(x).all()
    report('tensor',start,**meta,wall=perf_counter()-start,cpu_s=process_time()-cpu,
           fields=pack(x),control=pack(y),scores=compare(x,y,mono),details=details)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('mode',choices=('1','2','3','survey','standard','fine'))
    p.add_argument('depth',type=int,choices=range(1,9))
    p.add_argument('--mono',action='store_true')
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
