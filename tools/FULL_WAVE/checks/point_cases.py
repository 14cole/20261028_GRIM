"""Check extended tip grading on whole surfaces outside the selection cases."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave import solve
from .ghost_compare import reference, bodies
from .metrics import score, report
from .tip_trial import profile


# Angled, opposed, reentrant and truncated profiles cover distinct tip types.
# All lengths are meters. A zero impedance denotes bare PEC.
CASES = {
    'cone':(2.4,0.,profile('cone')),
    'ogive':(2.4,0.,profile('ogive')),
    'short':(1.31,0.,profile('ogive')),
    'tall':(3.11,0.,profile('cone')),
    'twin':(2.9,0.,[(0.,.23),(.049,.024),(.049,-.05),(0.,-.173)]),
    'pocket':(2.22,0.,[(0.,.006),(.059,.162),(.071,.162),(.071,-.156),(0.,-.156)]),
    'flared':(2.53,0.,[(0.,.155),(.083,.076),(.091,.05),(.091,-.131),(0.,-.131)]),
    'truncated':(2.02,0.,[(0.,.21),(.006,.21),(.058,.014),(.058,-.19),(0.,-.19)]),
    'lossy':(2.19,85.+48.j,[(0.,.181),(.045,.012),(.051,-.022),(.051,-.112),(0.,-.112)]),
    'rim':(1.81,12.-78.j,[(0.,.143),(.048,.026),(.048,-.157),(0.,-.157)]),
}
MODES = ['ghost','auto','triangles','graded']
ANGLES = np.arange(181.)
STORE = Path('scratch/points')
SIDES = 96
PANEL = 32


def setup(name,mode):
    f,z,meridian = CASES[name]
    if mode=='ghost':
        return f,([(2,int(z!=0),0,0,meridian)],{},{1:z} if z else {})
    # Force the same triangle settings as TIPS before testing the extra cap.
    controls = dict(threads=4)
    if mode!='auto':
        controls.update(algorithm='dense',spacing=.16,grading=.65,minimum=1200,
                        angular_interpolation=False,tip_refine=mode=='graded')
    kwargs = {} if not z else dict(blocks={'*':dict(minus='pec',plus='air',impedance=[z.real,z.imag])})
    return f,dict(options=controls,**kwargs)


def run(name,mode,plan=False):
    ghz,args = setup(name,mode)
    STORE.mkdir(exist_ok=True,parents=True)
    ref = STORE/f'{name}-ghost.npy'
    path = STORE/f'{name}-{mode}.npy'
    meta = dict(name=name,mode=mode,ghz=ghz,path=str(path))
    if mode=='ghost':
        if plan:
            raise ValueError('Choose a 3-D case for a plan')
        start = perf_counter()
        old = reference(name,ghz,ANGLES,PANEL//2,geometry=args)
        field = reference(name,ghz,ANGLES,PANEL,geometry=args)
        np.save(STORE/f'{name}-half.npy',old)
        np.save(path,field)
        return report('point',start,**meta,**score(old,field))
    _,_,curve = CASES[name]
    skin = bodies.turned(curve,SIDES)[:,:,[0,2,1]]*[1.,-1.,1.]
    if not plan:
        control = np.load(ref,allow_pickle=False)
    start = perf_counter()
    try:
        result = solve(skin,[ghz],[0.],90.-ANGLES,**args,plan=plan,progress=None)
    except ValueError as e:
        return report('refused',start,**meta,reason=str(e))
    if plan:
        return report('plan',start,**meta,details=result[0])
    a = result.field.reshape(-1,4)
    np.save(path,a)
    return report('point',start,**meta,details=result.diagnostics[0],**score(a[:,:2],control))


if __name__ == '__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('name',choices=CASES)
    p.add_argument('mode',choices=MODES)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
