"""Try several ways of handling oversized or extra batches of volume directions."""
from argparse import ArgumentParser
from contextlib import ExitStack
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np
from scipy.linalg import qr,solve_triangular

from fullwave import illumination,volume,solve
from .moment_cuts import prepare
from .volume_series import capture
from .metrics import report

TESTS = ('turn','direct','space')
STRATEGIES = ('separate','partition','retain','spread')


def setup(name):
    args = prepare('turn' if name=='turn' else 'coarse')
    if name!='turn':
        args['options'].update(angular_interpolation=False,volume_cells=8)
        args['frequencies'] = args['frequencies'][:2]
        if name=='space':
            args['azimuths'] = np.arange(65)*360./65
            args['elevations'] = [-55.,-25.,5.,35.,65.]
    return args


def carry(source,points,magnetic,k,d,r,pol,tol,info):
    cap = info['direction_basis']
    x,y = source.inputs
    anchor = source.basis
    p = anchor.stats['degree']
    basis = illumination._coefficients(x,y,magnetic,p)
    new = illumination._coefficients(r,pol,magnetic,p)
    q,u = qr(basis,mode='economic')
    mix = solve_triangular(u,q.T@new)
    miss = np.linalg.norm(basis@mix-new,axis=0)
    if np.max(miss)>1.e-10:
        return
    center = (points.min(axis=0)+points.max(axis=0))*.5
    def phase(v):
        return np.exp(1j*k*(v@center))*np.prod(np.sinc(k*d*v/(2*np.pi)),axis=1)
    mix = mix*(phase(r)[None,:]/phase(x)[:,None])
    gain = float(np.sum(abs(mix),axis=0).max())
    if not gain<=16:
        return
    trial = object.__new__(illumination.Directions)
    trial.order = trial.inverse = np.arange(len(r))
    trial.mix = np.asfortranarray(mix)
    trial.rank = 0
    trial.values = anchor.values
    trial.stats = dict(rank=0,reused=len(x),looks=len(r),degree=p,gain=gain,
                       rejected=0,installed=0,solves=0,cold_retries=0)
    cap['batches'].append(trial.stats)
    return trial


def strategy(original,mode):
    def run(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,conductor,info,**kw):
        select = illumination.Directions.select
        reuse = mode in ('retain','spread')
        def pick(points,magnetic,k,d,r,pol,tol,info,cancel):
            if reuse and hasattr(conv,'basis'):
                return carry(conv,points,magnetic,k,d,r,pol,tol,info)
            result = select(points,magnetic,k,d,r,pol,tol,info,cancel)
            if reuse and result is not None:
                index = result.order[:result.rank]
                conv.inputs = r[index],pol[index]
                conv.basis = result
            return result
        cap = info.get('direction_basis',{}).get('direction_limit',len(r))
        pieces = []
        count = (len(r)+cap-1)//cap
        order = np.arange(len(r))
        chunks = ([order[i::count] for i in range(count)] if mode=='spread'
                  else np.array_split(order,count))
        with patch.object(illumination.Directions,'select',pick):
            for part in chunks:
                pieces.append(original(points,chi,kd,d,conv,r[part],pol[part],tx,tol,cancel,
                                       progress,conductor,info,**kw))
        fields,iterations,residuals = zip(*pieces)
        return np.concatenate(fields)[np.argsort(np.concatenate(chunks))],max(iterations),max(residuals)
    return run


def run(name,mode):
    args = setup(name)
    history = {}
    with ExitStack() as stack:
        if mode in ('partition','retain','spread'):
            stack.enter_context(patch.object(volume,'_fields',strategy(volume._fields,mode)))
        stack.enter_context(patch.object(volume.Convolution,'apply',
                                        capture('product',volume.Convolution.apply,history)))
        start,cpu = perf_counter(),process_time()
        result = solve(**args)
        duration,work = perf_counter()-start,process_time()-cpu
    fields = result.field
    assert np.isfinite(fields).all()
    np.save(f'scratch/ray_{mode}_{name}.npy',fields)
    report('direction_batches',start,name=name,mode=mode,profile=history,
           wall=duration,cpu_s=work,details=result.diagnostics)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=TESTS)
    p.add_argument('mode',choices=STRATEGIES+('ship',))
    run(**vars(p.parse_args()))
