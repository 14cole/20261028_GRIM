"""Exchange electric and normalized magnetic fields on opaque impedance walls."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import solve,trace_law
from fullwave.materials import ETA0,C0
from orchestration.checks.full_wave import bodies
from .ghost_compare import mesh,data
from .metrics import report
from .sweeps import surface


R = np.array([[0.,-1.],[1.,0.]])
I = np.eye(2)
SPHERES = {'null':1.,'rim':.992,'slant':1.+.012j,'loss':(100+15j)/ETA0,
           'mild':(25+50j)/ETA0,'pole':(1+310j)/ETA0,'hard':-.65j}
CYLINDERS = ('opaque','inductive','capacitive')
BOXES = ('cube','pair','tensor','radial')
MODES = ('ordinary','average','resistive')


def ordinary(z,kind):
    assert kind=='skin'
    delta = .25*np.sqrt(.5*np.sum(abs(z)**2,axis=(-1,-2),keepdims=True))
    d = np.linalg.inv(2*z+delta*I)
    w = .5*(I+delta*d)
    return w@z,(.5*I-w)@R,R@d@R


def average(z,kind):
    """Average the two laws in the same current basis, before solving."""
    a,b,d = ordinary(z,kind)
    e,f,g = ordinary(-R@np.linalg.inv(z)@R,kind)
    return .5*(a-g),.5*(b+f.swapaxes(-2,-1)),.5*(d-e)


def resistive(z,kind):
    """Dissipative auxiliary with conductance preserved by dual rotation."""
    assert kind=='skin'
    zi = np.sqrt(abs(np.linalg.det(z)))[...,None,None]
    d = np.linalg.inv(z+zi*I)
    w = zi*d
    return w@z,(.5*I-w)@R,R@d@R


def exchange(field):
    """Input and output propagation directions have opposite signs in GRIM."""
    return field[..., [1,0,3,2]]*np.array([-1,-1,1,1])


def law(t):
    return dict(minus='pec',plus='air',impedance=t)


def box(name,inverse,scalar):
    half = np.array([.054,.035,.026])
    t = bodies.box(-half,half)+[.02,-.03,.005]
    if name=='tensor':
        imp = np.array([.35+.1j,1.3-.4j,.58+.3j])
        spec = {}
        for j in range(3):
            v = imp.copy()
            if inverse:
                a,b = (j+1)%3,(j+2)%3
                v[a],v[b] = 1./v[b],1./v[a]
            spec[str(j)] = law(dict(diagonal=list(v*ETA0)))
        return (t,np.tile(np.repeat(np.arange(3),2),2),tuple(spec)),spec
    if name=='radial':
        def radial(p,f):
            z = .8+.3j+np.sin(p[:,0]*11)*.15+p[:,2]*(1.3+2.j)
            return ETA0*(1/z if inverse else z)
        return t,{'*':law(radial)}
    return t,{'*':scalar(1 if name=='cube' else .28+.5j)}


def inputs(name,inverse,native=False):
    def scalar(z):
        v = ETA0*(1/z if inverse else z)
        return law(v if native else dict(diagonal=[v]*3))
    if name in BOXES:
        t,spec = box(name,inverse,scalar)
        return dict(mesh=t,frequencies=[.8],azimuths=np.arange(0.,360.,5.),
                    elevations=[-22.,15.,37.],blocks=spec)
    if name in CYLINDERS:
        t,_ = mesh(name,72)
        return dict(mesh=t,frequencies=[1.4],azimuths=[0.],elevations=90.-np.arange(73)*2.5,
                    blocks={'*':scalar(data(name)[-1][1]/ETA0)})
    return dict(mesh=bodies.ball_mesh(.1,3),frequencies=[1.3091],
                azimuths=np.arange(0.,180.,5.),elevations=[0.,17.],
                blocks={'*':scalar(SPHERES[name])})


def reference(name):
    if name in CYLINDERS:
        with np.load(f'scratch/ghost-{name}-1.4-2.5-32.npz') as f:
            np.testing.assert_array_equal(f['theta'],np.arange(73)*2.5)
            a = np.zeros((1,73,4),complex)
            a[0,:,:2] = f['truth']
            return a
    if name in SPHERES:
        k = 1.3091*2*np.pi*1.e8/C0
        f = .1*surface(np.array([k]),SPHERES[name])[0]
        a = np.zeros((36,2,4),complex)
        a[...,:2] = f
        return a


def projected(world,frame):
    """Original projection, including the isotropic dot product."""
    left = frame[:,None]
    z = (left@world@left.swapaxes(-1,-2))/ETA0
    return (z+z.swapaxes(-1,-2))*.5


def run(name,method,bi,level):
    native = method=='installed'
    integrated = method=='integrated'
    limit = 192 if name in BOXES else 700 if name in SPHERES else None
    options = dict(threads=1,precision='double',minimum=limit if level=='standard' else None,
                   interior_points=0,quality='standard' if level=='stock' else level)
    if native or integrated:
        options['dual_wall'] = True
    action = trace_law.terms if native or integrated else globals()[method]
    projector = trace_law.project if native or integrated else projected
    label = '_'.join((name,'bi' if bi else 'mono',level,method))
    results = {}
    samples = []
    begin = perf_counter()
    for inverse in range(1 if name in ('null','cube') else 2):
        args = inputs(name,inverse,native)
        args.update(options=options,progress=None,transmitter=(28.,-10.) if bi else None)
        with patch.object(trace_law,'terms',action),patch.object(trace_law,'project',projector):
            start,cpu = perf_counter(),process_time()
            value = solve(**args)
            seconds,work = perf_counter()-start,process_time()-cpu
        results['y' if inverse else 'x'] = value.field[:,:,0]
        d = value.diagnostics[0]
        if native or integrated:
            assert d['dual_wall']
        samples.append(dict(inverse=bool(inverse),elapsed=seconds,work=work,
                            dof=d['dof'],sectors=d['sectors'],residual=d['relative_residual'],
                            pivot=d['pivot_ratio'],alerts=d['alerts']))
    assert not bi or name in BOXES
    target = reference(name)
    if target is not None:
        results['exact'] = target
    assert all(np.isfinite(a).all() for a in results.values())
    np.savez(Path('scratch')/f'wall_{label}.npz',**results)
    report('wall_duality',begin,name=name,label=label,method=method,bi=bi,level=level,
           samples=samples,elapsed=sum(r['elapsed'] for r in samples),
           work=sum(r['work'] for r in samples))


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('name',choices=(*SPHERES,*CYLINDERS,*BOXES))
    parser.add_argument('method',choices=(*MODES,'installed','integrated'))
    parser.add_argument('--bi',action='store_true')
    parser.add_argument('--level',choices=('standard','stock','fine'),default='standard')
    run(**vars(parser.parse_args()))
