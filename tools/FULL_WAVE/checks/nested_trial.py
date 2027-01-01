"""Time nested interpolative elimination against retained-row refinement."""
from argparse import ArgumentParser
from pathlib import Path
from time import perf_counter,process_time
import sys

import numpy as np

from fullwave.direct import Stats
from fullwave.correction import action
from .tree_data import load,audit
from .nested_inverse import fit
from .metrics import report,score,peak_mib


def corrections(h,b,tree,log):
    order = h.order
    rhs = b[order]*h.weight[:,None] if h.weight is not None else b[order]
    norm = np.linalg.norm(rhs,axis=0)
    v = np.zeros(rhs.shape,dtype=complex,order='F')
    residual = rhs
    tol = max(2.e-6,.08*h.cfg.tolerance)
    for step in range(5):
        tic = perf_counter()
        v += tree.solve(residual)
        pause = perf_counter()
        residual = rhs-action(h.root,v,h.cfg,None)
        error = float(np.max(np.linalg.norm(residual,axis=0)/norm))
        log.append(dict(product_s=perf_counter()-pause,inverse_s=pause-tic,relative=error))
        print('correction',step,error,file=sys.stderr,flush=True)
        if not np.isfinite(error):
            raise ValueError('Nonfinite residual')
        if error<=tol or error>1.e4:
            break
    x = np.empty_like(v)
    x[order] = v
    return x,error<=tol


def run(path,method,width,hold,tolerance,promote,seed,trial):
    start = perf_counter()
    h,b,w,meta = load(path)
    n = len(h)
    assert h.cfg.symmetric and b.shape==(n,128) and h.cfg.dtype==np.complex64
    meta.update(method=method,width=width,hold=hold,tolerance=tolerance,promote=promote,
                trial=trial,seed=seed,n=n,columns=b.shape[1],input=str(path))
    log = []
    def event(d):
        log.append(d)
        print(d,file=sys.stderr,flush=True)
    stats = Stats()
    budget = h.cfg.budget
    nested = method not in ('plain','prefix')
    tick,cpu = perf_counter(),process_time()
    try:
        if nested:
            tree,details = fit(h.root,width,hold,tolerance,method,promote=promote,seed=seed,trace=event)
            stored = tree.storage()
        else:
            if promote:
                raise ValueError('No extra precision option for this baseline')
            h.cfg.factor_tolerance = None if method=='plain' else tolerance
            budget.enter('factorization',budget.limit)
            tree = h.factor(stats,None)
            stored = tree.bytes
        pause = perf_counter()
        if nested:
            steps = []
            x,ok = corrections(h,b,tree,steps)
            details['residuals'] = steps
        else:
            budget.enter('substitution',budget.limit)
            x = h.solve(b,stats,None,tree)
            details = dict(defect=getattr(budget,'defect',None),times=stats.seconds)
            ok = True
        done,end = perf_counter(),process_time()
    except (np.linalg.LinAlgError,ValueError) as e:
        return report('refused',start,**meta,reason=str(e),nodes=log,
                      wall=perf_counter()-tick,cpu_s=process_time()-cpu)
    used = peak_mib()
    del tree,h,budget
    h,s,t,_ = load(path)
    np.testing.assert_array_equal(b,s)
    np.testing.assert_array_equal(w,t)
    verification = audit(h,b,x)
    field = np.sum(x*w,axis=0)
    with np.load(path.with_name(path.stem+'-current-fields.npz'),allow_pickle=False) as ref:
        baseline,original = ref['z'],ref['x']
    change = float(np.max(np.linalg.norm(x-original,axis=0)/np.linalg.norm(original,axis=0)))
    report('nested',start,**meta,factor_s=pause-tick,solve_s=done-pause,wall=done-tick,cpu_s=end-cpu,
           factor_bytes=stored,peak_solve_MiB=used,log=details,converged=bool(ok),**verification,
           current_change=change,**score(field,baseline),
           values=field.view(float).tolist(),control=baseline.view(float).tolist())


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('method',choices=('id','lu','qr','real','gram','plain','prefix'))
    p.add_argument('--path',type=Path,default=Path('scratch/tree4.npz'))
    p.add_argument('--width',type=int,default=768)
    p.add_argument('--hold',type=int,default=96)
    p.add_argument('--seed',type=int,default=291)
    p.add_argument('--promote',action='store_true')
    p.add_argument('--tolerance',type=float,default=.01)
    p.add_argument('--trial',type=int,default=1)
    run(**vars(p.parse_args()))
