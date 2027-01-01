"""Profile complete volume solves and hold raw fields for Krylov alternatives."""
from argparse import ArgumentParser
from contextlib import contextmanager
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np
from scipy.sparse.linalg import LinearOperator

from fullwave import Options,solve,volume
from .cell_pulse import problem
from .electrical_cells import args
from .metrics import report
from .prism_sweeps import pack
from .tensor_cases import compare


SAMPLES = ('electric','magnetic','dense','loss','radial','mapped')


PROBES = {
    'dual': (14,1.58,1.8,1.8,(0.,0.)),
    'close':(14,1.58,1.8,1.8-1.e-9,(0.,0.)),
    'oblique':(14,1.58,1.8,1.8,(23.,17.)),
    'small':(14,1.58,1.+2.e-6,1.,(23.,17.)),
    'contrast':(18,2.3,5.9,1.05,(23.,17.)),
    'large':(40,2.73,3.75,1.,(23.,17.)),
    'paired':(40,2.21,4.5-.16j,1.12-.035j,(23.,17.)),
}


def probe(name,n):
    from .tensor_cases import directions
    from .tensor_reference import R,CENTER,Profile,C0,coefficients,pattern
    from orchestration.checks.full_wave.bodies import ball_mesh
    size,ka,eps,mu,tx = PROBES[name]
    assert size==n
    az,el,_ = directions(False)
    medium = dict(eps=dict(diagonal=[eps]*3),mu=mu)
    job = dict(mesh=ball_mesh(R,4)+CENTER,frequencies=[ka*C0/(2*np.pi*R*1.e9)],
               azimuths=az,elevations=el,transmitter=tx,materials={'a':medium},
               blocks={'*':dict(minus='a',plus='air')},progress=None,
               options=dict(threads=1,volume_cells=n,volume_extrapolate=False))
    profile = Profile((eps,0.,0.),(mu,0.,0.))
    series = coefficients(profile,ka,degree=28,analytic=True)
    ref = pattern(series,ka/R,np.repeat(az,len(el)),np.tile(el,len(az)),tx)
    return job,ref


def fixture(name,n):
    if name in PROBES:
        return probe(name,n)
    if name in ('radial','mapped'):
        job,ref,_ = problem(name,2.2,str(n),4)
    else:
        job,ref,_ = args(name,0)
        job['options'].update(volume_cells=n,volume_extrapolate=False)
    del job['options']['power_check']
    return job,ref


class Timed(LinearOperator):
    def __init__(self,operator):
        super().__init__(operator.dtype,operator.shape)
        self.operator = operator
        self.calls = 0
        self.cpu = self.duration = 0.

    def _matvec(self,x):
        start,cpu = perf_counter(),process_time()
        y = self.operator.matvec(x)
        self.calls += 1
        self.duration += perf_counter()-start
        self.cpu += process_time()-cpu
        return y

    def record(self):
        return dict(calls=self.calls,wall=self.duration,cpu_s=self.cpu)


@contextmanager
def trial(method,history):
    context = {}
    fields = volume._fields
    def observe(points,chi,kd,d,conv,r,pol,tx,*args,**kw):
        context.update(points=points,chi=chi,kd=kd,d=d,conv=conv,tx=tx)
        return fields(points,chi,kd,d,conv,r,pol,tx,*args,**kw)
    direct = volume.gmres
    def run(a,b,M,**kw):
        system = Timed(a)
        pre = Timed(M)
        tic,cpu = perf_counter(),process_time()
        log = {}
        if method in ('gmres','compact'):
            z,status = direct(system,b,M=pre,**kw)
        else:
            from .krylov import solve as alternative
            z,status = alternative(method,system,b,pre,kw,log,context,len(history))
        log.update(cpu_s=process_time()-cpu,wall=perf_counter()-tic,
                   status=int(status),system=system.record(),pre=pre.record())
        history.append(log)
        return z,status
    with patch.object(volume,'gmres',run),patch.object(volume,'_fields',observe):
        yield


def run(name,n,method):
    job,ref = fixture(name,n)
    # Earlier builds have only GMRES and lack this selector. Keep a way
    # to measure that solver without invoking any automatic retries.
    if method=='compact' or hasattr(Options,'volume_iteration'):
        job['options']['volume_iteration'] = 'compact' if method=='compact' else 'gmres'
    history = []
    meta = dict(name=name,n=n,method=method,options=job['options'],
                history=history,ghz=job['frequencies'][0])
    start,cpu = perf_counter(),process_time()
    try:
        with trial(method,history):
            out = solve(**job)
    except ValueError as exc:
        report('krylov_refused',start,**meta,cpu_s=process_time()-cpu,reason=str(exc))
        return
    wall,ticks = perf_counter()-start,process_time()-cpu
    x = out.field.reshape(-1,4)
    report('krylov',start,**meta,wall=wall,cpu_s=ticks,detail=out.diagnostics[0],
           score=compare(x,ref,False),truth=pack(ref),values=pack(x))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=(*SAMPLES,*PROBES))
    p.add_argument('n',type=int)
    p.add_argument('method',nargs='?',default='gmres')
    run(**vars(p.parse_args()))
