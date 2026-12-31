"""Do axial row skeletons speed up Maxwell assembly at a checked error?"""
from argparse import ArgumentParser
from time import perf_counter,process_time
import numpy as np
from scipy.linalg import interpolative

from fullwave.direct import row_plan,support_points
from fullwave.solver import Options,_preflight,_model
from .baseline import fixture
from .metrics import report


def setup(ghz,rows,offset,quality='survey',coated=False):
    t = fixture('rocket',ghz)[0]
    options = Options(quality=quality)
    skin = {'*':dict(minus='pec',plus='air',impedance=[100.,15.])} if coated else None
    scene = _model(t,np.zeros(len(t),int),('',),skin,{},'.',options,None,ghz)
    p = _preflight(scene,ghz,181,options,None,None)
    op = p.operator
    raw = row_plan(p.blocks)[0]
    xyz = support_points(op)
    x = xyz[:,np.ptp(xyz,axis=0).argmax()]*p.k/(2*np.pi)
    order = raw[np.argsort(x[raw],kind='stable')]
    first = max(0,min(int(len(raw)*offset)-rows//2,len(raw)-rows))
    return op,order[first:first+rows],x


def sample(x,indices,rng,count):
    """Represent the whole interval and oversample the nearest end."""
    if len(indices)<=count:
        return indices
    n = min(len(indices),max(count,len(indices)//8))
    first = rng.choice(indices[:n],count//2,replace=False)
    rest = rng.choice(indices,count,replace=False)
    a = np.r_[first,rest]
    return a[np.sort(np.unique(a,return_index=True)[1])[:count]]


def trial(op,rows,cols,x,threads,tol,training,validation,reference,case):
    rng = np.random.default_rng(81273)
    start = perf_counter()
    tic = process_time()
    key = sample(x,cols,rng,training+validation)
    rng.shuffle(key)
    tic1 = perf_counter()
    training = min(training,len(key)-validation)
    y = op.submatrix(rows,key,threads=threads)
    tic2 = perf_counter()
    # Scale samples so that remote or nearly pure cross-polar interactions
    # do not disappear under those with much stronger coupling.
    w = y[:,:training].T.copy()
    power = np.linalg.norm(w,axis=1)
    w /= np.maximum(power,power.max()*1.e-3)[:,None]
    rank,idx,p = interpolative.interp_decomp(w,tol*.02,rand=False)
    fit = np.zeros((len(rows),rank),complex)
    fit[idx[:rank]] = np.eye(rank)
    fit[idx[rank:]] = p.T
    check = y[:,training:]
    diff = check-fit@check[idx[:rank]]
    checked = np.linalg.norm(diff)/np.linalg.norm(check)
    check_cols = np.max(np.linalg.norm(diff,axis=0)/np.maximum(np.linalg.norm(check,axis=0),1.e-100))
    choose = rng.choice(idx[rank:],min(12,len(rows)-rank),replace=False)
    used = np.r_[idx[:rank],choose]
    tic3 = perf_counter()
    local = op.submatrix(rows[used],cols,threads=threads)
    tic4 = perf_counter()
    actual = fit@local[:rank]
    diff = actual[choose]-local[rank:]
    rows_check = np.linalg.norm(diff)/max(np.linalg.norm(local[rank:]),1.e-100)
    done = perf_counter()
    cpu = process_time()-tic
    diff = actual-reference
    err = np.linalg.norm(diff)/np.linalg.norm(reference)
    worst = np.max(np.linalg.norm(diff,axis=0)/np.maximum(np.linalg.norm(reference,axis=0),1.e-100))
    report('id',start,**case,tolerance=tol,training=training,rank=rank,validation=validation,
           validation_frobenius=float(checked),validation_columns=float(check_cols),
           validation_rows=float(rows_check),worst_column=float(worst),
           relative_frobenius=float(err),sample_s=tic2-tic1,interpolation_s=tic3-tic2,
           assembly_s=tic4-tic3,expansion_s=done-tic4,trial_s=done-start,cpu_s=cpu)


def run(ghz,rows,offset,quality,coated,gap,training,validation,tol,threads):
    op,take,x = setup(ghz,rows,offset,quality,coated)
    lo,hi = x[take].min(),x[take].max()
    for side in [-1,1]:
        dist = lo-x if side<0 else x-hi
        cols = np.flatnonzero(dist>=gap)
        cols = cols[np.argsort(dist[cols],kind='stable')]
        if len(cols)<2*(max(training)+validation):
            continue
        case = dict(ghz=ghz,quality=quality,dof=op.size,rows=len(take),offset=offset,coated=coated,
                    gap=gap,lo=float(lo),hi=float(hi),side=side,columns=len(cols),native_threads=threads)
        tic = process_time()
        start = perf_counter()
        exact = op.submatrix(take,cols,threads=threads)
        report('raw',start,**case,cpu_s=process_time()-tic,relative_frobenius=0.)
        for n in training:
            trial(op,take,cols,x,threads,tol,n,validation,exact,case)
        del exact


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=3.)
    p.add_argument('--offset',type=float,default=.6)
    p.add_argument('--rows',type=int,default=384)
    p.add_argument('--gap',type=float,default=3.)
    p.add_argument('--quality',default='survey')
    p.add_argument('--coated',action='store_true')
    p.add_argument('--training',nargs='+',type=int,default=[144,288])
    p.add_argument('--validation',type=int,default=64)
    p.add_argument('--tol',type=float,default=1.e-5)
    p.add_argument('--threads',type=int,default=4)
    run(**vars(p.parse_args()))
