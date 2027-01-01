"""Compare the pinned independent impedance option, using its own edge sizing."""
import argparse
from pathlib import Path
from time import perf_counter,process_time
import numpy as np

from .baseline import load,fixture,REV,REVISED,SHARP
from .coated_suite import model
from .metrics import report
from .rocket_suite import detail
from fullwave.materials import ETA0
from fullwave.files import frame


def run(ghz,kind,reference,plan,limit,revised=False,sharp=False):
    revision = SHARP if sharp else REVISED if revised else REV
    other = load(revision)
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    t,az,el,_ = fixture('rocket',ghz)
    directions = frame(az,el)[0]
    z = complex(*model(kind)['blocks']['*']['impedance'])
    start,cpu = perf_counter(),process_time()
    args = dict(name='rocket',kind=kind,ghz=ghz,rev=revision,ohm=[z.real,z.imag],eta=ETA0,limit_GiB=limit)
    try:
        shape = MeshShape(t)
        surface = other.skin_of(shape)
        finer = float(other.finer_for(np.array([[z/ETA0]]),1)[0])
        edge = other.Size.of(shape,1.).side(ghz,finer)
        skin = other.even(surface,edge)
        if np.any(skin.coat!=1):
            raise ValueError('Comparator input skin has a bare patch')
        a = other.System(skin,ghz,threads=4,impedance=[0.,z/ETA0])
        needed = other._bytes(a.size,len(directions))/2**30
        args.update(dof=int(a.size),edge_m=float(edge),estimated_GiB=float(needed),
                    elapsed_cpu_s=process_time()-cpu)
        if plan or needed>limit:
            return report('plan',start,**args,over_limit=bool(needed>limit))
        made = perf_counter()
        a.fill()
        filled = perf_counter()
        a.factor()
        factored = perf_counter()
        x = a.fields(directions)
        done = perf_counter()
    except (ValueError,ArithmeticError) as exc:
        return report('refused',start,**args,reason=str(exc))
    times = dict(mesh=made-start,assembly=filled-made,factor=factored-filled,fields=done-factored)
    args['elapsed_cpu_s'] = process_time()-cpu
    label = 'sharp' if sharp else 'revised' if revised else 'external'
    path = Path('scratch')/f'{kind}-{label}-rocket-{ghz:g}.npy'
    control = Path('scratch')/f'{kind}-{reference}-rocket-{ghz:g}.npy'
    np.save(path,x)
    report('baseline',start,**args,times=times,wall_s=done-start,save=str(path),reference=str(control),
           cross_m=float(abs(x[:,2]).max()),**detail(x,np.load(control)))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--ghz',type=float,default=1.5)
    p.add_argument('--kind',choices=['loaded','inductive','capacitive'],default='loaded')
    p.add_argument('--reference',default='fine')
    p.add_argument('--plan',action='store_true')
    p.add_argument('--limit',type=float,default=11.)
    version = p.add_mutually_exclusive_group()
    version.add_argument('--revised',action='store_true',help='Use the second pinned comparator')
    version.add_argument('--sharp',action='store_true',help='Use the third pinned comparator')
    run(**vars(p.parse_args()))
