"""Compare two sharp edge terminations on a coated bicone to GHOST."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave import solve
from .ghost_compare import bodies,reference,misses
from .metrics import report,score


def geometry(shape):
    radius,depth,slope = .096,.002,.1
    z = radius*slope
    core = [(0.,z),(radius,0.),(0.,-z)]
    height = z+np.hypot(1.,slope)*depth
    if shape=='flat':
        tip = height-(radius+depth)*slope
        edge = [(radius+depth,tip),(radius+depth,-tip)]
    else:
        edge = [(height/slope,0.)]
    outer = [(0.,height),*edge,(0.,-height)]
    props = {'outer':(2.72-.08j,1.15-.02j)}
    return [(4,0,1,0,core),(3,0,1,0,outer)],props,{},depth


def surface(shape,sides,explicit):
    segments,prop,_,depth = geometry(shape)
    def turn(profile):
        return bodies.turned(profile,sides)[:,:,[0,2,1]]*[1.,-1.,1.]
    metal,outer = [turn(line[-1]) for line in segments]
    eps,mu = prop['outer']
    mat = dict(outer=dict(eps=eps,mu=mu))
    if explicit:
        specs = dict(core=dict(minus='pec',plus='outer'),skin=dict(minus='outer',plus='air'))
        blocks = np.repeat(np.arange(2),[len(metal),len(outer)])
        return (np.concatenate([metal,outer]),blocks,tuple(specs)),dict(materials=mat,blocks=specs)
    stack = dict(minus='pec',plus='air',layers=[dict(material='outer',thickness_m=depth)])
    return metal,dict(materials=mat,blocks={'*':stack})


def run(shape,mode,ghz,sides,panels,quality,minimum,plan,threads,mirror=False):
    theta = np.linspace(0.,180.,181)
    target = Path('scratch')/f'bevel-{shape}-{ghz:g}-{panels}'
    args = dict(name=shape,method=mode,ghz=ghz,sides=sides,panels=panels,
                quality=quality,minimum=minimum)
    if mode=='ghost':
        if panels%2:
            raise ValueError('Even panel count required for a refinement pair')
        profile = geometry(shape)[:3]
        tic = perf_counter()
        old = reference(shape,ghz,theta,panels//2,geometry=profile)
        toc = perf_counter()
        y = reference(shape,ghz,theta,panels,geometry=profile)
        report('ghost',tic,**args,first_s=toc-tic,**score(old,y),misses=misses(old,y,theta))
        np.savez(str(target)+'.npz',old=old,field=y,theta=theta)
        return
    obj,props = surface(shape,sides,mode=='drawn')
    options = dict(quality=quality,minimum=minimum,threads=threads)
    if mode=='automatic':
        options.update(dict(bevel_ratio=3.) if shape=='flat' else dict(miter_limit=12.))
        if mirror:
            options.update(algorithm='cyclic',mirror_rings=True)
            args.update(mirror=True)
    if mode=='drawn':
        options.update(algorithm='cyclic',mirror_rings=True)
    start = perf_counter()
    try:
        out = solve(obj,[ghz],[0.],90.-theta,options=options,plan=plan,**props)
    except ValueError as error:
        return report('refused',start,**args,options=options,reason=str(error))
    wall = perf_counter()-start
    if plan:
        return report('plan',start,**args,options=options,details=out[0])
    suffix = '-mirror' if args.get('mirror') else ''
    save = str(target)+f'-{mode}-{quality}-{minimum}-{sides}{suffix}.npy'
    field = out.field[0,:,0]
    np.save(save,field)
    with np.load(str(target)+'.npz',allow_pickle=False) as f:
        np.testing.assert_array_equal(theta,f['theta'])
        y = f['field']
    report('bevel',start,**args,save=save,wall_s=wall,options=options,
           details=out.diagnostics[0],cross_m=float(abs(field[:,2:]).max()),
           **score(field[:,:2],y),misses=misses(field[:,:2],y,theta))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('shape',choices=('flat','point'))
    p.add_argument('mode',choices=('automatic','drawn','ghost'))
    p.add_argument('--ghz',type=float,default=1.7)
    p.add_argument('--sides',type=int,default=72)
    p.add_argument('--panels',type=int,default=32)
    p.add_argument('--quality',default='standard')
    p.add_argument('--minimum',default=None,type=int)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--plan',action='store_true')
    p.add_argument('--mirror',action='store_true')
    run(**vars(p.parse_args()))
