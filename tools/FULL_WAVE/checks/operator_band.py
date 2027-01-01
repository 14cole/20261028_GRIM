"""Dense operator interpolation with out-of-sample tests and a reused inverse.

This experimental driver uses a single common mesh and directly evaluates
the current solution and the radiation integral at every requested frequency.
"""
from __future__ import annotations

from contextlib import ExitStack,contextmanager
from time import perf_counter
from unittest.mock import patch
import warnings
import numpy as np
from scipy.linalg import lu_factor,lu_solve,LinAlgWarning
from scipy.linalg.blas import daxpy

from fullwave.assembly import Operator
from fullwave import direct
from fullwave.frequency import weights
from fullwave.materials import C0
from fullwave.topology import check


assemble = direct.assemble
factor_and_solve = direct.factor_and_solve


def knots(freq,n):
    f = np.asarray(freq)
    if f.ndim!=1 or len(f)<n+2 or np.any(f<=0.) or len(np.unique(f))!=len(f) or n<3:
        raise ValueError('Need distinct positive frequencies and at least two holdouts')
    unit = 2.*(f-f.min())/np.ptp(f)-1.
    nodes = np.unique(abs(unit[None,:]+np.cos(np.arange(n)*np.pi/(n-1))[:,None]).argmin(1))
    if len(nodes)!=n:
        raise ValueError('The sampled frequencies are too sparse for this order')
    rest = np.setdiff1d(np.arange(len(freq)),nodes)
    # Interpolate f Z, avoiding the simple scalar-potential pole at f=0.
    u = weights(unit[nodes],unit[rest])
    if not np.isfinite(u).all() or abs(u).sum(1).max()>6.:
        raise ValueError('Ill-conditioned frequency nodes')
    return nodes,rest,u*f[nodes]/f[rest,None]


def combine(arrays,coef,cancel=None):
    """Real coefficients on contiguous complex matrices, no stacked copy."""
    shape = arrays[0].shape
    if any(a.shape!=shape or not a.flags.c_contiguous or a.dtype!=complex for a in arrays):
        raise ValueError('Need identical C-order complex double matrices')
    result = np.zeros(shape,complex)
    output = result.view(float).ravel()
    for a,c in zip(arrays,coef,strict=True):
        values = a.view(float).ravel()
        for i in range(0,output.size,2**21):
            check(cancel)
            s = slice(i,i+2**21)
            if not np.shares_memory(daxpy(values[s],output[s],a=float(c)),output):
                raise ValueError('Unexpected temporary in BLAS update')
    return result


def spot(operator,blocks,threads,cancel,rng,rows):
    """Recompute complete physical rows, then reduce them directly with a lift."""
    _,plans = direct.row_plan(blocks)
    choices = []
    for raw,which,sign in plans:
        positions = np.sort(rng.choice(len(raw),min(len(raw),rows),replace=False))
        choices.append((positions,raw[positions],which[positions],sign[positions]))
    selected = np.unique(np.concatenate([r for _,r,_,_ in choices]))
    z = operator.submatrix(selected,threads=threads,cancel=cancel)
    answers = []
    for q,(test,raw,which,sign) in zip(blocks,choices,strict=True):
        value = np.empty((len(raw),len(q.rows)),complex)
        for i,p in enumerate(q.lifts):
            wanted = which==i
            if wanted.any():
                m = z[np.searchsorted(selected,raw[wanted])]
                value[wanted] = (p.T@m.T).T*sign[wanted,None]
        answers.append((test,value))
    return answers,len(selected)


def discrepancy(z,probe):
    rows,exact = probe
    return float((np.linalg.norm(z[rows]-exact,axis=1)/
                  np.maximum(np.linalg.norm(exact,axis=1),1.e-30)).max())


def sample_defect(rhs,x,probe):
    rows,exact = probe
    diff = exact@x-rhs[rows]
    denom = np.maximum(np.linalg.norm(rhs,axis=0),1.e-100)
    return float(np.sqrt(len(rhs)/len(rows))*np.max(np.linalg.norm(diff,axis=0)/denom))


class Anchor:
    """One LU retained per symmetry sector with full-column defect tests."""
    def __init__(self,iterations=4):
        self.factor = None
        self.iterations = iterations
        self.pivot = 1.

    def solve(self,z,b,stats,cancel,log):
        if self.factor is not None:
            residual = b
            x = np.zeros_like(b,order='F')
            last = 1.
            tic = perf_counter()
            for i in range(self.iterations):
                check(cancel)
                x += lu_solve(self.factor,residual,check_finite=False)
                residual,err = direct._residual(z,b,x,cancel)
                log['applications'] += 1
                if not np.isfinite(err):
                    break
                if err<5.e-9:
                    stats.record('reuse',tic)
                    log['accepted'] += 1
                    stats.solved_columns += b.shape[1]
                    stats.factors.append('nearby-lu')
                    stats.minimum_pivot = min(stats.minimum_pivot,self.pivot)
                    stats.residual = max(stats.residual,err)
                    return x
                if err>=last or err**(self.iterations/(i+1))>1.e-6:
                    break
                last = err
            stats.record('reuse',tic)
            log['rebuilds'] += 1
        check(cancel)
        self.factor = None
        tic = perf_counter()
        with warnings.catch_warnings():
            warnings.simplefilter('error',LinAlgWarning)
            self.factor = lu_factor(z.copy(order='F'),overwrite_a=True,check_finite=False)
        diag = abs(self.factor[0].diagonal())
        self.pivot = float(diag.min()/diag.max())
        stats.record('factor',tic)
        stats.minimum_pivot = min(stats.minimum_pivot,self.pivot)
        stats.factors.append('fresh-lu')
        tic = perf_counter()
        x = lu_solve(self.factor,b,check_finite=False)
        stats.solved_columns += b.shape[1]
        stats.record('solve',tic)
        tic = perf_counter()
        _,err = direct._residual(z,b,x,cancel)
        stats.record('residual',tic)
        if not np.isfinite(err) or err>1.e-7:
            raise ValueError('Full residual check failed after a fresh LU')
        stats.residual = max(stats.residual,err)
        return x


class Sweep:
    """Single band, fixed discretization, in-core complex128 matrices."""
    def __init__(self,grid,n=0,*,reuse=False,rows=18,threshold=2.e-7,capacity=2.e9):
        self.freq = np.sort(np.array(grid))
        self.sample = {}
        self.basis = {}
        self.reuse = reuse
        self.rows = rows
        self.threshold = threshold
        self.capacity = capacity
        self.anchor = {}
        self.current = {}
        self.layout = None
        self.random = np.random.default_rng(8985)
        self.log = dict(knots=0,predicted=0,successful=0,rows=0,max_row=0.,
                        max_defect=0.,matrix_reject=0,current_reject=0,
                        applications=0,accepted=0,rebuilds=0,stored=0)
        self.order = np.arange(len(grid))
        self.nodes = []
        if n:
            self.nodes,rest,values = knots(self.freq,n)
            self.sample = dict(zip(rest,values,strict=True))
            self.log['knots'] = len(self.nodes)
            self.order = np.r_[self.nodes,rest]

    def validate(self,operator,blocks):
        if not isinstance(operator,Operator):
            raise ValueError('Use a single homogeneous Green function')
        def items():
            yield operator.t
            yield operator.par[[7,8,9,15]]
            for p in [operator.map]+[q for b in blocks for q in b.lifts]:
                yield p.indptr
                yield p.indices
                yield p.data
            for b in blocks:
                yield b.multiplicity
        if self.layout is None:
            required = (int(self.reuse)+len(self.nodes))*sum(len(q.rows)**2 for q in blocks)*16
            if required>self.capacity:
                raise ValueError('Matrix interpolation needs too much additional memory')
            self.log['stored'] = required
            self.layout = [a.copy() for a in items()]
        elif any(not np.array_equal(a,b) for a,b in zip(self.layout,items(),strict=True)):
            raise ValueError('The assembly basis changed inside the frequency window')

    def assemble(self,operator,blocks,threads,cancel,stats,files=None):
        if files is not None:
            raise ValueError('In-memory matrices required')
        self.validate(operator,blocks)
        ghz = operator.k0*C0/(2.e9*np.pi)
        index = int(abs(self.freq-ghz).argmin())
        if abs(self.freq[index]-ghz)>ghz*1.e-12:
            raise ValueError('Unexpected frequency')
        self.current = {}
        self.source = (operator,blocks,threads,cancel,stats)
        self.rebuilt = None
        probes = [None]*len(blocks)
        log = self.log
        if index in self.sample:
            tic = perf_counter()
            matrices = [combine([self.basis[i][j] for i in self.nodes],self.sample[index],cancel)
                        for j in range(len(blocks))]
            stats.record('frequency_combination',tic)
            tic = perf_counter()
            probes,count = spot(operator,blocks,threads,cancel,self.random,self.rows)
            log['rows'] += count
            delta = max(discrepancy(m,p) for m,p in zip(matrices,probes,strict=True))
            log['predicted'] += 1
            log['max_row'] = max(log['max_row'],delta)
            stats.record('frequency_check',tic)
            if not np.isfinite(delta) or delta>self.threshold:
                log['matrix_reject'] += 1
                del matrices
                matrices = assemble(*self.source)
                probes = [None]*len(blocks)
            else:
                log['successful'] += 1
        else:
            matrices = assemble(*self.source)
            if index in self.nodes:
                self.basis[index] = tuple(matrices)
        self.current = {id(m):(i,p) for i,(m,p) in enumerate(zip(matrices,probes,strict=True))}
        return matrices

    def solve(self,z,b,stats,cancel=None,precision='double',panel=256):
        if precision not in ('scipy','double'):
            raise ValueError('Use double precision in the continuation trial')
        sector,probe = self.current[id(z)]
        if self.rebuilt is not None:
            z = self.rebuilt[sector]
            probe = None
        def fresh(m):
            if self.reuse:
                return self.anchor.setdefault(sector,Anchor(6)).solve(m,b,stats,cancel,self.log)
            return factor_and_solve(m,b,stats,cancel,precision,panel)
        x = fresh(z)
        if probe is not None:
            tic = perf_counter()
            err = sample_defect(b,x,probe)
            self.log['max_defect'] = max(self.log['max_defect'],err)
            stats.record('frequency_check',tic)
            if not np.isfinite(err) or err>self.threshold*5.:
                self.log['current_reject'] += 1
                self.rebuilt = assemble(*self.source)
                x = fresh(self.rebuilt[sector])
        return x

    @contextmanager
    def active(self):
        with ExitStack() as ctx:
            ctx.enter_context(patch.object(direct,'assemble',self.assemble))
            ctx.enter_context(patch.object(direct,'factor_and_solve',self.solve))
            yield self
