"""Projection-only profile on actual Maxwell rows and symmetry orbits."""
from argparse import ArgumentParser
import ctypes as ct
from pathlib import Path
import subprocess
import sys
from time import perf_counter,process_time

import numpy as np
from fullwave.assembly import _Map,_parallel,reduce_rows
from fullwave.axial import _layout
from fullwave.native import I,P
from fullwave.solver import Options,_input,_model,_preflight
from .baseline import fixture
from .metrics import report


def compile_trial():
    path = Path('scratch/projections.dll' if sys.platform=='win32' else 'scratch/projections.so')
    path.parent.mkdir(exist_ok=True)
    opts = ['-fPIC'] if sys.platform!='win32' else []
    subprocess.run(['zig','cc','-march=x86_64','-O3','-std=c11','-ffp-contract=off',
                    '-fno-math-errno','-Wall','-Wextra','-Werror','-shared','-s',*opts,
                    'checks/projection_kernels.c','-o',str(path)],check=True)
    return path


def prepare(ghz,n):
    mesh = fixture('rocket',ghz)[0]
    opts = Options(quality='survey',threads=1,algorithm='axial')
    scene = _model(*_input(mesh,'m'),None,{},'.',opts,None,ghz)
    plan = _preflight(scene,ghz,360,opts,None,None)
    op = plan.operator
    raw,_,parts,_,sources,_ = _layout(op,plan.blocks,8)
    rows = raw[np.linspace(0,len(raw)-1,n).astype(int)]
    matrix = op.submatrix(rows,threads=1)
    for name,groups,order in [('natural',plan.blocks,None),('axial',parts,sources)]:
        lifts = [p.tocsr() for q in groups for p in q.lifts]
        if order is None:
            yield name,matrix,lifts
        else:
            yield name,np.ascontiguousarray(matrix[:,order]),[p[order].tocsr() for p in lifts]


def alternate(lib,mode,z,p,dest,out,threads):
    if mode==5:
        return reduce_rows(z,p,threads,None,out,dest)
    m,n = z.shape
    k = p.shape[1]
    indices = None
    if mode>=3:
        p = p.T.tocsr()
        indices = p.indices
    if mode==2:
        indices = np.flatnonzero(np.diff(p.indptr))
    if indices is not None:
        indices = np.asarray(indices,dtype=np.int32) | ((p.data<0).astype(np.int32)<<31)
    ptr = None if indices is None else indices.ctypes.data
    lift = _Map(p)
    def work(i,j):
        lib.trial(mode,i,j,n,z.ctypes.data,dest.ctypes.data,ct.byref(lift),k,out.ctypes.data,ptr)
    _parallel(m,threads,work,I(0),None)
    return out


def run(ghz,n,cycles,threads,modes):
    import os
    if int(os.environ.get('OPENBLAS_NUM_THREADS','0'))!=threads:
        raise ValueError('Set OPENBLAS_NUM_THREADS to match --threads')
    lib = ct.CDLL(str(compile_trial().resolve()))
    lib.trial.argtypes = [I,I,I,I,P,P,P,I,P,P]
    lib.trial.restype = None
    rng = np.random.default_rng(275)
    dest = np.array(rng.permutation(n)+1,dtype=np.int32)
    dest[1::3] *= -1
    names = ('original','signed','forward','grouped','unroll','production')
    for layout,matrix,lifts in prepare(ghz,n):
        expected = []
        pos = np.abs(dest)-1
        for p in lifts:
            oracle = np.empty((n,p.shape[1]),complex)
            oracle[pos] = (matrix@p)*np.sign(dest[:,None])
            expected.append(oracle)
        outputs = [np.empty_like(x) for x in expected]
        for cycle in range(cycles):
            for mode in rng.permutation(modes):
                start = perf_counter()
                cpu = process_time()
                for p,out in zip(lifts,outputs):
                    alternate(lib,int(mode),matrix,p,dest,out,threads)
                elapsed,used = perf_counter()-start,process_time()-cpu
                err = max(float(abs(a-b).max()) for a,b in zip(outputs,expected))
                report('projection_trial',start,method=names[mode],layout=layout,cycle=cycle,
                       ghz=ghz,shape=matrix.shape,projections=len(lifts),
                       used_columns=sum(p.nnz for p in lifts),wall_s=elapsed,cpu_s=used,max_abs=err)
                if err>1.e-12:
                    raise AssertionError('Projection differs from direct sparse multiplication')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--ghz',type=float,default=4.)
    p.add_argument('--n',type=int,default=112)
    p.add_argument('--cycles',type=int,default=4)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--modes',type=int,nargs='+',default=list(range(6)))
    run(**vars(p.parse_args()))
