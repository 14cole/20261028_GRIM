"""Search for shared corrections across illuminations of a reciprocal surface."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import numpy as np
from scipy.linalg import blas,eigh

from fullwave import correction
from fullwave.topology import check
from . import warm_trial


METHODS = ('standard','observe','eigen','subset','project')


def direction(r,scale,tol,method,log,cancel=None):
    """Right singular directions from a tiny Gram matrix. Check tail per column."""
    tic = perf_counter()
    m,n = r.shape
    if method=='subset':
        check(cancel)
        active = np.flatnonzero(np.linalg.norm(r,axis=0)/scale>.35*tol)
        sub,control = r,None
        if 0<len(active)<n:
            sub = np.asfortranarray(r[:,active])
            control = np.eye(n)[active]
        log.append(dict(kept=sub.shape[1],active=len(active),seconds=perf_counter()-tic))
        return sub,control
    gram = np.zeros((n,n),complex,order='F')
    for j in range(0,m,4096):
        check(cancel)
        part = np.asfortranarray(r[j:j+4096],dtype=complex)
        gram = blas.zherk(1.,part,lower=1,trans=2,beta=1.,c=gram,overwrite_c=1)
    gram /= scale[:,None]
    gram /= scale[None,:]
    energy,v = eigh(gram,lower=True,overwrite_a=True,check_finite=False,driver='evd')
    energy = np.maximum(energy,0.)
    power = (abs(v)**2*energy).cumsum(axis=1)
    def width(limit):
        return int(n-np.searchsorted(power.max(axis=0),limit**2,side='right'))
    keep = max(1,width(.35*tol))
    active = np.flatnonzero(power[:,-1]>(.35*tol)**2)
    iset = dict(kept=keep,active=len(active),spectrum=energy.tolist(),bounds=[
        width(level*tol) for level in (.1,.35,.7,.95,3.,10.)])
    control = None
    sub = r
    if method in ('eigen','project') and keep<n:
        basis = v[:,-keep:]
        reduce = basis/scale[:,None]
        control = basis.conj().T*scale[None,:]
        sub = r@reduce
    iset['seconds'] = perf_counter()-tic
    log.append(iset)
    return sub,control


def iterate(self,b,cancel,method,steps):
    """Accept only with a fresh action on the full final currents."""
    if self.cache_bytes or self.root is None:
        raise ValueError('Use preloaded residual blocks')
    self.cfg.budget.need(self.transfer+b.size*128+b.shape[1]**2*128)
    scale = np.maximum(np.linalg.norm(b,axis=0),1.e-100)
    x = np.zeros_like(b,dtype=complex,order='F')
    r = b
    log = self.log
    tol = log['residual_target']
    columns = 0
    probe = method=='observe'
    for step in range(5):
        check(cancel)
        narrow = None
        right = r
        if step:
            right,narrow = direction(r,scale,tol,method,steps,cancel)
        tic = perf_counter()
        delta = self.factor.solve(right,cancel)
        columns += right.shape[1]
        if narrow is not None:
            delta = delta@narrow
        x += delta
        log['inverse_s'] += perf_counter()-tic
        tic = perf_counter()
        if method=='project' and step==1:
            # One minimum-residual search in the span of all the updates.
            # A fresh residual on the result is mandatory below.
            image = correction.action(self.root,delta,self.cfg,cancel)
            gram = image.conj().T@image
            rhs = image.conj().T@r
            coef = np.linalg.lstsq(gram,rhs,rcond=1.e-10)[0]
            x += delta@(coef-np.eye(len(coef)))
            del image,gram,rhs,coef
            log['products'] += 1
        del delta,right,narrow
        r = b-correction.action(self.root,x,self.cfg,cancel)
        log['products'] += 1
        error = float(np.max(np.linalg.norm(r,axis=0)/scale))
        log['action_s'] += perf_counter()-tic
        if step:
            steps[-1]['error_after'] = error
        if not step:
            log['initial_maximum'] = max(log['initial_maximum'],error)
        if error<=tol:
            if probe:
                inspect = []
                direction(r,scale,tol,method,inspect,cancel)
                log['solved_spectrum'] = inspect[0]
            self.stats.corrections += step
            log['final_maximum'] = max(log['final_maximum'],error)
            log['max_corrections'] = max(log['max_corrections'],step)
            log['columns'] += b.shape[1]
            log['corrected_columns'] += columns-b.shape[1]
            return x
    raise ValueError(f'Remaining relative residual {error:.4g} exceeds target {tol:.4g}')


def run(method,path,tolerance,trial):
    steps = []
    original = warm_trial.report
    def report(case,start,**data):
        original(case,start,selection=method,trial=trial,directions=steps,**data)
    def alternative(self,b,cancel):
        return iterate(self,b,cancel,method,steps)
    with patch.object(warm_trial,'report',report):
        if method=='standard':
            warm_trial.replay(path,'keep',128,3.,.85,tolerance,True)
        else:
            with patch.object(correction.Inverse,'solve',alternative):
                warm_trial.replay(path,'keep',128,3.,.85,tolerance,True)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('method',choices=METHODS)
    p.add_argument('--path',type=Path,default=Path('scratch/tree4.npz'))
    p.add_argument('--trial',type=int,default=1)
    p.add_argument('--tolerance',type=float,default=.03)
    run(**vars(p.parse_args()))
