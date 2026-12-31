"""Reproduce discarded hybrid variants without exposing them as solver options."""
from contextlib import contextmanager,ExitStack
from time import perf_counter
from unittest.mock import patch

import numpy as np
from fullwave import hybrid, volume, solve
from .sweeps import exact
from .metrics import report
from orchestration.checks.full_wave.bodies import ball_mesh,box


def cuboid(x,points,d,k,count,cancel,taps):
    out = np.zeros((len(x),3,len(points),count),complex)
    for i,site in enumerate(x):
        a,c = volume.kernel((site-points)/d,k*d)
        out[i,:,:,:3] = a.transpose(1,0,2)
        if count==6:
            for u in range(3):
                j,l = (u+1)%3,(u+2)%3
                out[i,u,:,3+j] = -c[:,l]
                out[i,u,:,3+l] = c[:,j]
    return out.reshape(len(x)*3,-1)


class FitOnly(hybrid.Coupled):
    """Initial pilot returned the least-squares fit to all receivers."""
    def feedback(self,b):
        return (self.c@self.inverse(b)).reshape(-1,self.count)

    def check(self,b):
        u = self.inverse(b)
        residual = self.test@u-b
        defect = float(np.linalg.norm(residual[:self.n])/max(np.linalg.norm(b[:self.n]),1.e-100))
        err = np.linalg.norm(residual[self.cut:].reshape(-1,3),axis=1).max(initial=0.)/self.s.spacing
        data = self.detail
        data['boundary_residual'] = max(data['boundary_residual'],defect)
        data['held_max'] = max(data['held_max'],float(err))
        return u,np.zeros(self.fit*3,complex)


@contextmanager
def variant(label):
    with ExitStack() as stack:
        if label!='aligned':
            original = hybrid.skin
            def uncapped(*args,cell=None):
                return original(*args)
            stack.enter_context(patch.object(hybrid,'skin',uncapped))
        if label=='taps':
            stack.enter_context(patch.object(hybrid,'Coupled',FitOnly))
        if label in ('taps','stationary'):
            stack.enter_context(patch.object(hybrid,'_probe_volume',cuboid))
        if label in ('taps','stationary','matched'):
            stack.enter_context(patch.object(hybrid.Coupled,'replace_phase',lambda *args:None))
        if label not in ('exterior','slab','aligned'):
            stack.enter_context(patch.object(volume,'_exterior',lambda *args:None))
        if label=='exterior':
            stack.enter_context(patch.object(volume,'_cut_contrast',lambda chi,v,normal:chi))
        yield


def test(label):
    start = perf_counter()
    e,u = 1.65-.01j,1.19-.003j
    shell = ball_mesh(.1,2)
    opts = dict(threads=1,minimum=120,volume_cells=6)
    result = solve((np.concatenate([shell,.6*shell]),np.repeat([0,1],len(shell)),('a','m')),
        [.52],[12.],[24.],blocks=dict(a=dict(minus='v',plus='air'),m=dict(minus='pec',plus='v')),
        materials=dict(v=dict(eps=e,mu=u)),options=opts,progress=None)
    ref = exact.sphere(.06,[(.1,e,u)],.52)
    field = result.field.ravel()[:2]
    t = box([-.04]*3,[.04]*3)
    shape = np.concatenate([t,t+[.14,.01,.02]]),np.repeat([0,1],len(t)),('a','m')
    opts = dict(volume_cells=4,minimum=76,threads=1)
    media = dict(v=dict(eps=dict(axis='x',at_m=[-.04,.04],values=[1.6,1.9]),
                        mu=dict(diagonal=[1.,1.11,1.03])))
    def run(a,b):
        return solve(shape,[.66],a[0],a[1],transmitter=b,options=opts,progress=None,
               blocks=dict(a=dict(minus='v',plus='air'),m=dict(minus='pec',plus='air')),
               materials=media).field.reshape(4)
    a,b = (33.,7.),(41.,-26.)
    x,y = run(a,b),run(b,a)
    report('hybrid_stages',start,label=label,shell_db=float(abs(20*np.log10(abs(field/ref))).max()),
           complex_error=float(abs(field/ref-1.).max()),held=result.diagnostics[0]['conductor']['held_max'],
           reciprocity=float(abs(x-y[[0,1,3,2]]).max()/abs(x).max()))


if __name__=='__main__':
    import sys
    with variant(sys.argv[1]):
        test(sys.argv[1])
