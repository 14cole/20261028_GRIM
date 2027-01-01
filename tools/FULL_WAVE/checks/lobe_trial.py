"""Isolate rotation reduction and sharing of complex modal factors."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter

import numpy as np

from fullwave.files import frame
from .lobes import build
from .metrics import report,score
from .modal_pair import compute
from .prism_sweeps import pack


def name(n,kind,h,restore):
    return f"{n}-{kind}-{h:g}"+('' if restore else '-raw')


def covariance(op,modes):
    """Assemble the ordinary dense matrix, then move every entry by one step."""
    z = op.submatrix(np.arange(op.size),threads=1)
    ids,s = modes.index,modes.sign
    perm = np.empty(op.size,int)
    sign = np.empty(op.size,float)
    perm[ids] = np.roll(ids,1,axis=0)
    sign[ids] = s*np.roll(s,1,axis=0)
    d = (z[np.ix_(perm,perm)]*sign[:,None]*sign[None,:])-z
    return dict(matrix_max=float(abs(d).max()),relative=float(np.linalg.norm(d)/np.linalg.norm(z)),
                over=int((abs(d)>1.e-11).sum()))


def run(n,kind,method,h,restore,threads):
    az = np.arange(60.)*6.+.1
    el = 19.*np.cos(np.deg2rad(az))+.07
    r,pol = frame(az,el)
    label = name(n,kind,h,restore)
    file = Path('scratch')/('lobes-'+label+'.npz')
    file.parent.mkdir(exist_ok=True)
    args = dict(n=n,kind=kind,h=h,restore=restore,method=method,label=label)
    tic = perf_counter()
    m,p,op,j,u,modes = build(n,24.,kind,h,restore=restore)
    mesh = perf_counter()
    field,x,log = compute(op,m,j,u,modes,r,pol,None,method,threads)
    last = perf_counter()
    case = {}
    if method=='dense':
        np.savez(file,field=field,x=x,triangles=m.triangles)
        control = field
        current = 0.
        if n==3 and h==.036:
            case = covariance(op,modes)
    else:
        with np.load(file) as data:
            np.testing.assert_array_equal(m.triangles,data['triangles'])
            control = data['field']
            y = data['x']
            current = float(np.max(abs(x-y))/abs(y).max())
    report('lobes',tic,**args,**case,**log,dof=op.size,mesh_s=mesh-tic,wall_s=last-tic,
           current_change=current,field_max_m=float(abs(field-control).max()),
           geometric_m=p.error,field=pack(field),**score(field,control))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('n',type=int)
    p.add_argument('kind',choices=['pec','sheet','loaded'])
    p.add_argument('method',choices=['dense','cyclic','paired'])
    p.add_argument('--h',type=float,default=.017)
    p.add_argument('--raw',dest='restore',action='store_false')
    p.add_argument('--threads',type=int,default=4)
    run(**vars(p.parse_args()))
