"""Cancellable packed block LDL transpose for complex symmetric diagonal leaves.

A panel of width p stores the p by p diagonal pivot block D in ordinary
partial-pivot LU and the remaining p by (n-p) upper block T = D^-1 C.
This is L^T above the diagonal. The updated trailing matrix is A22 - C^T T.
Never conjugate. Keep the original input available for a stability test and
full partial-pivoted LU if a pivot outside the diagonal panel is needed.
"""
from __future__ import annotations
import numpy as np

from . import blocked
from .lowrank import _resident,block_norm
from .topology import check


PANEL = 256
MIN_SIZE = 1536


def _eliminate(d,c,piv,cancel):
    """Overwrite D and the panel pivots. Return T without destroying C."""
    piv[:] = blocked.decompose(d,128,cancel)
    if c.shape[1]:
        return blocked.substitute(d,piv,c,cancel=cancel)


def _swaps(perm):
    """Turn the row order into LAPACK's sequence of one-based pivots."""
    ids = np.arange(len(perm))
    pos,piv = ids.copy(),np.empty(len(perm),np.int32)
    for i,key in enumerate(perm):
        j = pos[key]
        piv[i] = j+1
        ids[j] = ids[i]
        pos[ids[j]] = j
    return piv


def workspace(n,dtype,panel=PANEL,*,regional=False):
    """Extra live bytes including the original input and the largest update."""
    width = min(n,panel)
    size = sum(min(panel,n-i)*(n-i) for i in range(0,n,panel))
    # One complete panel for the transpose solve and its absolute values,
    # diagonal symmetrization, two check vectors and their images.
    count = n*n+size+2*n*width+2*width**2+16*n
    if regional:
        # Simultaneous double and single panels and sorting workspace.
        count += 2*n*width+2*width**2+16*n
    return count*np.dtype(dtype).itemsize+4*n


class PackedLDL:
    """Block diagonal pivoting is conditional on passing the stability checks."""
    def __init__(self,a,panel=PANEL,cancel=None,*,verify=True,regional=False):
        if (a.ndim!=2 or len(a)<1 or a.shape[1]!=len(a) or
                a.dtype not in (np.complex64,np.complex128) or type(panel) is not int or panel<1):
            raise ValueError("Expected a square complex matrix and positive panel size")
        check(cancel)
        n = self.n = len(a)
        self.piv = np.empty(n,dtype=np.int32)
        self.pivot = 1.
        self.growth = 0.
        self.largest_rank = 0
        self.blocks = []
        size = 0
        for i in range(0,n,panel):
            end = min(i+panel,n)
            count = (end-i)*(n-i)
            self.blocks.append((i,end,slice(size,size+count)))
            size += count
        # A two-dimensional array lets FactorStore spill the whole factor
        # as one object. Never keep views of the buffer across solves.
        self.lu = np.empty((size,1),a.dtype)
        self.bytes = self.piv.nbytes+self.lu.nbytes
        self.swaps = None
        if regional:
            # Preserve the spatial ordering at the scale of four
            # panels. Test the stronger local diagonals first.
            order = np.lexsort((-abs(a.diagonal()),np.arange(n)//(4*panel)))
            self.swaps = _swaps(order),_swaps(np.argsort(order))
            self.bytes += 2*self.piv.nbytes
        panels = self._panels(self.lu)
        for i,end,z in panels:
            check(cancel)
            if verify and not np.array_equal(a[i:end,i:],a[i:,i:end].T):
                raise ValueError("The diagonal block is not transpose symmetric")
            if regional:
                z[:] = a[order[i:end,None],order[i:]]
            else:
                z[:] = a[i:end,i:]
        for j,(i,end,z) in enumerate(panels):
            check(cancel)
            d = z[:,:end-i]
            d[:] = .5*(d+d.T)
            c = z[:,end-i:]
            if regional and a.dtype==np.complex64:
                high = d.astype(complex,order='F')
                t = _eliminate(high,c,self.piv[i:end],cancel)
                d[:] = high
                del high
                if t is not None:
                    t = t.astype(d.dtype,order='F')
            else:
                t = _eliminate(d,c,self.piv[i:end],cancel)
            mag = abs(d.diagonal())
            if not np.isfinite(mag).all() or mag.max()==0:
                raise ValueError("Unusable pivot inside a reciprocal panel")
            ratio = float(mag.min()/mag.max())
            if not ratio>8*np.finfo(mag.dtype).eps:
                raise ValueError("Small pivot inside a reciprocal panel")
            self.pivot = min(self.pivot,ratio)
            if end==n:
                break
            growth = float(abs(t).max())
            if not growth<=12.:
                raise ValueError("Large multiplier inside a reciprocal panel")
            self.growth = max(self.growth,growth)
            for lo,hi,dest in panels[j+1:]:
                blocked.subtract_view(c[:,lo-end:hi-end].T,t[:,lo-end:],dest,cancel)
            c[:] = t
            del t
        if verify:
            # Pivoting is confined to D. Check the final substitutions
            # against the entire untouched leaf before releasing it.
            single = a.dtype==np.complex64
            rng = np.random.default_rng(2701+n)
            x = np.array(rng.choice([-1.,1.],size=(n,2)),dtype=a.dtype,order='F')
            b = blocked.product(a,x,cancel)
            y = self.solve(b,cancel)
            r = blocked.product(a,y,cancel)-b
            self.residual = block_norm(r)/max(block_norm(b),1.e-100)
            self.change = block_norm(y-x)/block_norm(x)
            if not (self.residual<=(5.e-6 if single else 1.e-11) and
                    self.change<=(2.e-3 if single else 1.e-7)):
                raise ValueError(f"Unstable reciprocal diagonal factor, residual "
                                 f"{self.residual:.6g}, solution change {self.change:.6g}")

    def _panels(self,data):
        return [(i,end,data[sl].reshape((end-i,self.n-i),order='F')) for i,end,sl in self.blocks]

    def solve(self,b,cancel=None,*,overwrite=False):
        check(cancel)
        x = b if overwrite else np.array(b,dtype=self.lu.dtype,order='F',copy=True)
        ld = blocked._column_view(x,self.lu.dtype,self.n)
        data = _resident(self.lu)
        if np.shares_memory(data,x) or np.shares_memory(self.piv,x):
            raise ValueError("Right-hand side overlaps its packed factor")
        if self.swaps is not None:
            backend = blocked.blas(data.dtype==np.complex64)
            backend.swap(x.shape[1],x.ctypes.data,ld,0,self.n,self.swaps[0])
        panels = self._panels(data)
        for i,end,z in panels[:-1]:
            blocked.subtract_view(z[:,end-i:].T,x[i:end],x[end:],cancel)
        for i,end,z in reversed(panels):
            d = z[:,:end-i]
            blocked.substitute(d,self.piv[i:end],x[i:end],cancel=cancel,overwrite=True)
            if end<self.n:
                blocked.subtract_view(z[:,end-i:],x[end:],x[i:end],cancel)
        if self.swaps is not None:
            backend.swap(x.shape[1],x.ctypes.data,ld,0,self.n,self.swaps[1])
        return x


def attempt(a,budget,cancel,*,regional=False):
    """Return None without changing A if space or pivot quality is inadequate."""
    if len(a)<MIN_SIZE:
        return None
    report = budget.reciprocal
    need = workspace(len(a),a.dtype,regional=regional)
    if need>budget.room:
        report['memory_skips'] += 1
        return None
    budget.need(need)
    report['attempts'] += 1
    try:
        factor = PackedLDL(a,cancel=cancel,regional=regional)
    except (ValueError,FloatingPointError):
        report['fallbacks'] += 1
        return None
    report['saved_bytes'] += a.nbytes+factor.piv.nbytes-factor.bytes
    report['maximum_residual'] = max(report['maximum_residual'],factor.residual)
    report['maximum_growth'] = max(report['maximum_growth'],factor.growth)
    return factor
