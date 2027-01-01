"""Experiment with writing the sector matrices directly from physical rows."""
import ctypes as ct
from pathlib import Path
import subprocess
import sys
from time import perf_counter
import numpy as np

from fullwave.assembly import _parallel
from fullwave.direct import slab_rows
from fullwave.native import I,P
from fullwave.topology import check


def build():
    path = Path('scratch')/('orbits.dll' if sys.platform=='win32' else 'orbits.so')
    path.parent.mkdir(exist_ok=True)
    subprocess.run(['zig','cc','-march=x86_64','-O3','-std=c11','-ffp-contract=off',
                    '-Wall','-Wextra','-Werror','-shared','-s','-fPIC',
                    'checks/orbits.c','-o',str(path)],check=True)
    lib = ct.CDLL(str(path.resolve()))
    lib.fw_orbits.argtypes = [I,I,I,I,P,I,P,I,P]
    lib.fw_orbits.restype = I
    return lib


class _Orbit(ct.Structure):
    _fields_ = [('columns',I),('stride',I),('dest',P),('start',P),('packed',P),
                ('probe',P),('gain',P),('out',P),('witness',P)]


def address(a):
    return None if a is None else a.ctypes.data


def prepare(targets,height,width):
    """Build signed input lists once per physical rectangle."""
    refs,views,witness = [],[],[]
    for t in targets:
        data = t.data
        if (data.dtype!=np.complex64 or data.ndim!=2 or data.strides[1]!=data.itemsize or
                data.strides[0]%data.itemsize or not data.flags.writeable):
            raise ValueError("Expected writable contiguous complex64 rows")
        rows,cols = data.shape
        stride = data.strides[0]//data.itemsize
        if stride<cols or max(stride,height,width,rows)>2**31-1:
            raise ValueError('Orbit matrix too large')
        seen = np.zeros(rows,bool)
        for (d,x,g,probe,_),p in zip(t.transforms,t.projections,strict=True):
            if not len(d):
                continue
            for idx,bound in ((d,rows),(x,height)):
                if (idx.shape!=d.shape or idx.dtype.kind not in 'iu' or idx.min()<0 or idx.max()>=bound or
                        len(np.unique(idx))!=len(idx)):
                    raise ValueError('Orbit map must be injective')
            if (g.shape!=d.shape or not np.isfinite(g).all() or np.iscomplexobj(g) or seen[d].any() or
                    p.shape!=(width,cols) or p.format!='csr' or p.nnz>width or np.any(np.diff(p.indptr)>1)
                    or np.iscomplexobj(p.data) or not np.all(abs(p.data)==1) or
                    p.indices.min(initial=0)<0 or p.indices.max(initial=0)>=cols):
                raise ValueError('Invalid signed orbit')
            seen[d] = True
            c = p.tocsc()
            start = np.ascontiguousarray(c.indptr,dtype=np.int32)
            packed = np.asarray(c.indices,dtype=np.int32) | ((c.data<0).astype(np.int32)<<31)
            dest = np.full(height,-1,np.int32)
            dest[x] = d
            gain = np.zeros(height)
            gain[x] = g
            sampled = snap = None
            if not t.cfg.symmetric:
                hit = np.flatnonzero(probe>=0)
                if len(hit):
                    sampled = np.full(height,-1,np.int32)
                    sampled[x[hit]] = np.arange(len(hit))
                    snap = np.empty((len(hit),cols),complex)
                    witness.append((t,d[hit],snap))
            refs.append((dest,start,packed,sampled,gain,data,snap))
            views.append(_Orbit(cols,stride,*map(address,refs[-1])))
        if not seen.all():
            raise ValueError('Missing projected destination row')
    array = (_Orbit*len(views))(*views)
    # Retain the arrays behind every pointer, including slices and snapshots.
    array.arrays = refs
    return array,witness


def evaluate(lib,views,height,width,z,offset,parts,threads,cancel):
    """Each physical row can be written independently."""
    if (z.dtype!=complex or z.ndim!=2 or not z.flags.c_contiguous or z.shape[1]!=width or
            offset<0 or offset+len(z)>height or not 0<parts<=width):
        raise ValueError('Misaligned orbit input')
    stop = I(0)
    def call(i,j):
        status = lib.fw_orbits(i,j,offset,width,z.ctypes.data,len(views),ct.byref(views),parts,ct.byref(stop))
        if status:
            raise InterruptedError('Orbit projection canceled')
    _parallel(len(z),threads,call,stop,cancel,interruptible=True)


def flush(witness,cancel):
    for target,active,exact in witness:
        check(cancel)
        target.h.sketch[:,target.selection] += target.sketch[:,active]@exact


def direct(it,targets,cols,a,b,lib,tile):
    tic = perf_counter()
    for t in targets:
        t.direct(cols,a,b)
    width,height = len(cols),len(it.rows)
    views,tests = prepare(targets,height,width)
    it.stats.record('reduction',tic)
    block = slab_rows(width)
    parts = max(1,(width+tile-1)//tile) if tile else 1
    for lo in range(0,height,block):
        x = it.integrate(it.rows[lo:lo+block],cols)
        tic = perf_counter()
        evaluate(lib,views,height,width,x,lo,parts,it.threads,it.cfg.cancel)
        it.stats.record('reduction',tic)
        del x
    tic = perf_counter()
    flush(tests,it.cfg.cancel)
    it.stats.record('reduction',tic)
