"""Resolve each test sheet on its input triangles, then change only sizing policy."""
from argparse import ArgumentParser
from contextlib import nullcontext
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import solve, displacement
from fullwave.assembly import waves
from fullwave.boundary import surface_system
from fullwave.direct import Stats,assemble,factor_and_solve,contract
from fullwave.files import frame
from fullwave.materials import ETA0,C0
from fullwave.symmetry import Symmetry
from fullwave.topology import index

from .displacement_trial import surface,CASES,LEVELS,GHZ,FOLDER
from .metrics import report,score


AZ = .7+np.arange(120)*3
EL = np.array([9.,31.,67.])
RAD = {'light':.04,'survey':.02,'standard':.012}
TREATMENT = ['local','pin']
REF = 'input'


def original(mesh,blocks,threads):
    """Use the entire labelled input as a fixed current space. No remeshing."""
    t,tag,names = mesh
    m = index(t,tag)
    values = np.array([complex(*blocks[key]['sheet']) for key in names])/ETA0
    k = 2*np.pi*(GHZ*1.e9/C0)
    op,j,mm,sectors = surface_system(m,Symmetry(np.zeros(3)),k,'sheet',values,0.,True)
    assert len(sectors)==1 and mm is None and np.array_equal(sectors[0].rows,np.arange(op.size))
    r,p = frame(AZ.repeat(len(EL)),np.tile(EL,len(AZ)))
    b,w = waves(m,j,k,r,p,threads=threads)
    stats = Stats()
    z, = assemble(op,sectors,threads,None,stats)
    current = factor_and_solve(z,b,stats,precision='double')
    f = (-1j*k/(4*np.pi))*contract(w,current)
    info = dict(dof=len(b),relative_residual=stats.residual,times=stats.seconds,
                alerts=stats.alerts,geometry_change=dict(max_m=0.,max_rad=0.))
    return f[:,[0,1,0,1],[0,1,1,0]],info


def run(name,mode,choice,threads,plan):
    mesh,blocks = surface(name)
    FOLDER.mkdir(exist_ok=True,parents=True)
    ref = FOLDER/f'{name}-input.npy'
    data = dict(name=name,mode=mode,choice=choice,ghz=GHZ)
    if mode==REF:
        if choice!='local' or plan:
            raise ValueError('The input reference has only one variant')
        tick = perf_counter()
        field,info = original(mesh,blocks,threads)
        path = ref
    else:
        path = FOLDER/f'{name}-{mode}-{choice}.npy'
        opts = dict(LEVELS[mode],threads=threads,geometry_tolerance=RAD[mode])
        data.update(options=opts)
        if not plan:
            y = np.load(ref,allow_pickle=False)
        logged = []
        keep = (patch.object(displacement,'refine',with_pins(displacement.refine))
                if choice=='pin' else nullcontext())
        tick = perf_counter()
        try:
            with keep:
                result = solve(mesh,[GHZ],AZ,EL,blocks=blocks,options=opts,plan=plan,progress=logged.append)
        except ValueError as e:
            return report('refused',tick,**data,reason=str(e),progress=logged)
        info = result[0] if plan else result.diagnostics[0]
        if plan:
            return report('geometry budget',tick,**data,details=info)
        field = result.field.reshape(-1,4)
        data.update(score(field,y))
    assert field.shape==(len(AZ)*len(EL),4) and np.isfinite(field).all()
    np.save(path,field)
    report('geometry cut',tick,**data,save=str(path),details=info,
           reciprocity=float(abs(field[:,2]-field[:,3]).max()/abs(field).max()))


def with_pins(method):
    """Test pinning vertices near a failed location in addition to local sizing."""
    def pin(*args,**kwargs):
        return method(*args,retain=True,**kwargs)
    return pin


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('name',choices=CASES)
    p.add_argument('mode',choices=[REF,*RAD])
    p.add_argument('--choice',choices=TREATMENT,default='local')
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--plan',action='store_true')
    run(**vars(p.parse_args()))
