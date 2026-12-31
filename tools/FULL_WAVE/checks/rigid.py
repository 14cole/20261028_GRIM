"""Rigid-transform, translation, and bistatic reciprocity on an asymmetric prism."""
import argparse
from time import perf_counter
import numpy as np
from scipy.spatial.transform import Rotation

from fullwave import solve
from fullwave.files import frame
from fullwave.materials import C0
from orchestration.checks.full_wave import bodies
from .metrics import score,report


def direction(angles,rot):
    r,p = frame(*angles)
    s = rot@r[0]
    view = tuple(np.rad2deg([np.arctan2(s[1],s[0]),np.arctan2(s[2],np.hypot(*s[:2]))]))
    return view,frame(*view)[1][0]@rot@p[0].T


def transformed(name,minimum,ghz):
    t = bodies.box([-.04,-.061,-.051],[.012,.05,.07])
    t = t@np.array([[1.,-.03,.07],[.2,1.4,-.15],[.2,.09,1.]])
    spec = dict(minus='pec',plus='air')
    args = dict(blocks={'*':spec},options=dict(minimum=minimum,symmetry=False),progress=None)
    if name=='opaque':
        spec.update(impedance=[25.,-37.])
    elif name=='solid':
        spec.update(minus='core')
        args['materials'] = dict(core=dict(eps=[2.9,-.08],mu=[1.07,-.03]))
    elif name=='sheet':
        args['blocks']['*'] = dict(sheet=[20.,3.])
        t = t[[5,11,1,7]]
    tx,rx = (21.,13.),(59.,-17.)
    k = 2*np.pi*ghz*1.e9/C0
    r = frame(*tx)[0][0]+frame(*rx)[0][0]
    def get(surface,send,recv):
        value = solve(surface,[ghz],[recv[0]],[recv[1]],transmitter=send,**args)
        return value.field[0,0,0][[0,2,3,1]].reshape(2,2),value.diagnostics[0]
    start = perf_counter()
    ref,d = get(t,tx,rx)
    for transform in ['reciprocal','translated','rotated','reflected']:
        if transform=='reciprocal':
            f,info = get(t,rx,tx)
            changed = f.T
        else:
            shift = np.array([.195,-.033,.817]) if transform=='translated' else np.zeros(3)
            rot = Rotation.from_rotvec([.24,-.7,.3]).as_matrix() if transform=='rotated' else np.eye(3)
            if transform=='reflected':
                rot[1,1] = -1.
            send,a = direction(tx,rot)
            recv,b = direction(rx,rot)
            f,info = get(t@rot.T+shift,send,recv)
            changed = (b.T@f@a)*np.exp(-1j*k*(shift@(rot@r)))
        row = dict(name=name,ghz=ghz,minimum=minimum,transform=transform,
                   original_dof=d['dof'],dof=info['dof'],warnings=info['alerts'],**score(changed,ref))
        report('invariant',start,**row)
        start = perf_counter()
        yield row


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--minimum',type=int,default=300)
    p.add_argument('--ghz',type=float,default=.82)
    p.add_argument('--names',nargs='+',default=['pec','sheet','opaque','solid'])
    a = p.parse_args()
    for name in a.names:
        list(transformed(name,a.minimum,a.ghz))
