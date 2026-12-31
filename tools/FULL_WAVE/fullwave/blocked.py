"""Cancellable blocked partial-pivoting LU on the BLAS and LAPACK shipped by SciPy.

Use the public Cython interfaces via their named capsules. Check the full
pointer signature before calling. Numeric pointers below refer to column-major
panels, possibly embedded inside larger matrices with leading dimension ld.
"""
from __future__ import annotations
import ctypes as ct
from functools import lru_cache

import numpy as np

from .topology import check


_PRODUCT_WORK = 320_000_000


class UnsupportedABI(RuntimeError):
    pass


def _binding(api, name, fmt, scalar):
    cap = api.get(name)
    if cap is None:
        raise UnsupportedABI(f"Missing SciPy Cython entry {name}")
    signature = ct.pythonapi.PyCapsule_GetName
    signature.argtypes = [ct.py_object]
    signature.restype = ct.c_char_p
    get = ct.pythonapi.PyCapsule_GetPointer
    get.argtypes = [ct.py_object,ct.c_char_p]
    get.restype = ct.c_void_p
    label = signature(cap)
    if not label:
        raise UnsupportedABI(f"Missing signature on {name}")
    kinds = {'c': 'char', 'i': 'int', 'z': '__pyx_t_'+scalar+'_complex'}
    expected = 'void ('+', '.join(kinds[c]+' *' for c in fmt)+')'
    if label.decode('ascii','replace')!=expected:
        raise UnsupportedABI(f"Unsupported SciPy Cython signature for {name}")
    prototype = ct.CFUNCTYPE(None,*([ct.c_void_p]*len(fmt)))
    return prototype(get(cap,label))


def _i(value):
    return ct.byref(ct.c_int(value))


class BLAS:
    """Pointer calls used only with validated complex64 or complex128 matrices."""
    def __init__(self, single):
        from scipy.linalg import cython_blas as blas, cython_lapack as lapack
        self.dtype = np.dtype(np.complex64 if single else np.complex128)
        code = 'c' if single else 'z'
        precision = 'float' if single else 'double'
        def load(module,name,fmt):
            return _binding(module.__pyx_capi__,code+name,fmt,precision)
        self._factor = load(lapack,'getrf','iiziii')
        self._swap = load(lapack,'laswp','iziiiii')
        self._multiply = load(blas,'gemm','cciiizzizizzi')
        self._triangular = load(blas,'trsm','cccciizzizi')
        self.constants = np.array([1.,-1.,0.],dtype=self.dtype)
        self.one = self.constants.ctypes.data
        self.neg = self.one+self.dtype.itemsize
        self.zero = self.neg+self.dtype.itemsize

    def factor(self, n, width, a, ld, piv, offset):
        info = ct.c_int()
        self._factor(_i(n),_i(width),a,_i(ld),piv.ctypes.data+4*offset,ct.byref(info))
        if info.value<0:
            raise ValueError("Invalid arguments in blocked LU")
        if info.value:
            raise ValueError("Singular current matrix. Check duplicate surfaces or ill-conditioning")
        piv[offset:offset+width] += offset

    def swap(self, count, a, ld, start, end, piv):
        if count:
            self._swap(_i(count),a,_i(ld),_i(start+1),_i(end),piv.ctypes.data,_i(1))

    def subtract(self, m, n, k, a, lda, b, ldb, c, ldc):
        self._multiply(b'N',b'N',_i(m),_i(n),_i(k),self.neg,a,_i(lda),b,_i(ldb),self.one,c,_i(ldc))

    def triangular(self, lower, height, width, a, ld, b, ldb=None):
        self._triangular(b'L',b'L' if lower else b'U',b'N',b'U' if lower else b'N',
                         _i(height),_i(width),self.one,a,_i(ld),b,_i(ld if ldb is None else ldb))


@lru_cache(2)
def blas(single):
    return BLAS(single)


def _operand(a):
    """Pass a positive-stride submatrix of a C or Fortran array to GEMM."""
    item = a.itemsize
    if a.flags.aligned:
        for axis,trans in ((0,b'N'),(1,b'T')):
            stride = a.strides[1-axis]
            if (a.strides[axis]==item and stride%item==0 and
                    a.shape[axis]<=stride//item<2**31):
                return a,trans,stride//item
    # The stride of a singleton dimension may be zero even if NumPy
    # considers the whole array Fortran contiguous. Force an actual copy.
    return np.array(a,order='F',copy=True),b'N',a.shape[0]


def product(a,b,cancel=None,*,negative=False):
    """Ordinary matrix product in the same worker pool as SciPy QR and LU.

    Both inputs can be views of larger matrices. Only their accessed
    logical rows and columns are passed to the BLAS. No conjugation.
    """
    check(cancel)
    if (a.ndim!=2 or b.ndim!=2 or a.shape[1]!=b.shape[0] or a.dtype!=b.dtype or
            a.dtype not in (np.complex64,np.complex128) or
            min(*a.shape,*b.shape)<1 or max(*a.shape,*b.shape)>=2**31):
        return -(a@b) if negative else a@b
    m,k = a.shape
    n = b.shape[1]
    try:
        backend = blas(a.dtype==np.complex64)
    except UnsupportedABI:
        return -(a@b) if negative else a@b
    a,ta,ld = _operand(a)
    b,tb,rd = _operand(b)
    c = np.empty((m,n),dtype=a.dtype,order='F')
    left,right,out = a.ctypes.data,b.ctypes.data,c.ctypes.data
    alpha = backend.neg if negative else backend.one
    # Split long products across output columns. If one column is
    # especially expensive, split the physical test rows as well.
    height = min(m,max(32,_PRODUCT_WORK//(32*k)))
    width = max(1,_PRODUCT_WORK//(height*k))
    for start in range(0,m,height):
        rows = min(height,m-start)
        for col in range(0,n,width):
            check(cancel)
            cols = min(width,n-col)
            backend._multiply(ta,tb,_i(rows),_i(cols),_i(k),alpha,
                              left+start*a.strides[0],_i(ld),right+col*b.strides[1],_i(rd),
                              backend.zero,out+(start+col*m)*c.itemsize,_i(m))
    return c


def _leading(a, backend, rows, cols):
    if (a.dtype!=backend.dtype or not a.flags.f_contiguous or a.shape!=(rows,cols) or
            not a.flags.writeable or max(rows,cols)>2**31-1 or min(rows,cols)<1 or not a.flags.aligned):
        raise ValueError("Blocked LU expects a writable column-major complex matrix")
    return int(a.ctypes.data), int(a.dtype.itemsize)


def decompose(a, panel=256, cancel=None):
    """In-place right-looking blocked LU. Pivot indices start at one."""
    n = len(a)
    backend = blas(a.dtype==np.complex64)
    base, stride = _leading(a,backend,n,n)
    if type(panel) is not int or panel<1:
        raise ValueError("LU panel width must be a positive integer")
    piv = np.empty(n,np.int32)
    for first in range(0,n,panel):
        check(cancel)
        end = min(first+panel,n)
        width = end-first
        top = base+stride*(n+1)*first
        backend.factor(n-first,width,top,n,piv,first)
        backend.swap(first,base,n,first,end,piv)
        # Limit the largest BLAS call to keep stop checks responsive.
        step = min(3072,max(128,320_000_000//max(1,(n-end)*width)))
        for col in range(end,n,step):
            check(cancel)
            size = min(n-col,step)
            corner = base+stride*n*col
            backend.swap(size,corner,n,first,end,piv)
            rhs = corner+stride*first
            backend.triangular(True,width,size,top,n,rhs)
            backend.subtract(n-end,size,width,top+stride*width,n,rhs,n,rhs+stride*width,n)
    return piv


def _column_view(a,dtype,rows):
    """Leading dimension for a mutable, possibly offset, Fortran row slice."""
    stride = dtype.itemsize
    if (a.dtype==dtype and a.shape==(rows,1) and a.flags.f_contiguous and
            a.flags.aligned and a.flags.writeable and 0<rows<2**31):
        return rows
    if (a.ndim!=2 or len(a)!=rows or a.dtype!=dtype or a.strides[0]!=stride or
            a.strides[1]%stride or not rows<=a.strides[1]//stride<2**31 or
            not 0<a.shape[1]<2**31 or not a.flags.aligned or not a.flags.writeable):
        raise ValueError("Expected a writable column-major view")
    return a.strides[1]//stride


def subtract_view(a,b,dest,cancel=None):
    """Subtract A B from a column-major view. A and B may be transposes."""
    if (a.ndim!=2 or b.ndim!=2 or dest.ndim!=2 or a.shape[1]!=b.shape[0] or
            dest.shape!=(a.shape[0],b.shape[1]) or b.dtype!=a.dtype or dest.dtype!=a.dtype or
            a.dtype not in (np.complex64,np.complex128) or
            min(*a.shape,*b.shape)<1 or max(*a.shape,*b.shape)>=2**31):
        raise ValueError("Expected compatible complex panel matrices")
    backend = blas(a.dtype==np.complex64)
    m,k = a.shape
    n = b.shape[1]
    left,ta,la = _operand(a)
    right,tb,lb = _operand(b)
    ld = _column_view(dest,a.dtype,m)
    if np.shares_memory(left,dest) or np.shares_memory(right,dest):
        raise ValueError("Overlapping input and output panels")
    # Split along both output axes when a tall triangular panel is used
    # to solve many right-hand sides at a higher node of the tree.
    height = max(1,min(m,_PRODUCT_WORK//max(1,32*k)))
    step = max(1,_PRODUCT_WORK//(height*k))
    for i in range(0,m,height):
        for j in range(0,n,step):
            check(cancel)
            backend._multiply(ta,tb,_i(min(m-i,height)),_i(min(n-j,step)),_i(k),backend.neg,
                              left.ctypes.data+i*left.strides[0],_i(la),
                              right.ctypes.data+j*right.strides[1],_i(lb),backend.one,
                              dest.ctypes.data+(i+j*ld)*dest.itemsize,_i(ld))


def subtract_product(a,b,dest,cancel=None):
    """Subtract a correction in place, including from a row slice of a parent."""
    kernel = blas(a.dtype==np.complex64)
    n,k = a.shape
    m = dest.shape[1]
    base,stride = _leading(a,kernel,n,k)
    b = np.asfortranarray(b,dtype=a.dtype)
    rhs,_ = _leading(b,kernel,k,m)
    ld = _column_view(dest,kernel.dtype,n)
    if np.shares_memory(dest,a) or np.shares_memory(dest,b):
        raise ValueError("Aliased low-rank correction")
    step = min(n,4096,max(64,_PRODUCT_WORK//(k*m)))
    width = max(1,_PRODUCT_WORK//(k*step))
    for i in range(0,n,step):
        for col in range(0,m,width):
            check(cancel)
            kernel.subtract(min(n-i,step),min(m-col,width),k,base+i*stride,n,
                            rhs+col*k*stride,k,dest.ctypes.data+(i+col*ld)*stride,ld)


def substitute(a, piv, rhs, panel=384, cancel=None, *, overwrite=False):
    """Forward and backward block substitutions using the same LU multiple times."""
    n = len(a)
    backend = blas(a.dtype==np.complex64)
    base, stride = _leading(a,backend,n,n)
    if (piv.dtype!=np.int32 or piv.shape!=(n,) or not piv.flags.c_contiguous or
            piv.min()<1 or piv.max()>n or panel<1 or type(panel) is not int):
        raise ValueError("Invalid pivots or panel size in blocked LU")
    b = rhs if overwrite else np.array(rhs,dtype=a.dtype,order='F',copy=True)
    ld = _column_view(b,backend.dtype,n)
    if np.shares_memory(b,a) or np.shares_memory(b,piv):
        raise ValueError("Right-hand side overlaps its factor")
    nb = b.shape[1]
    target = b.ctypes.data
    check(cancel)
    backend.swap(nb,target,ld,0,n,piv)
    for lower in (True,False):
        for step in range(0,n,panel):
            check(cancel)
            width = min(panel,n-step)
            first = step if lower else n-step-width
            top = base+stride*n*first
            src = target+stride*first
            backend.triangular(lower,width,nb,top+stride*first,n,src,ld)
            height = n-step-width
            off = (first+width) if lower else 0
            if height:
                block = min(4096,max(64,320_000_000//(width*nb)))
                for i in range(off,off+height,block):
                    check(cancel)
                    rows = min(off+height-i,block)
                    backend.subtract(rows,nb,width,top+stride*i,n,src,ld,target+stride*i,ld)
    return b


def thin_qr(matrix,cancel=None,*,panel=96):
    """Economic complex QR with cancellation points in both passes.

    LAPACK stores Q as a sequence of Householder reflectors below R.
    Factor one column panel at a time and apply its conjugate transpose
    to bounded pieces of the trailing matrix. Form the thin Q in place
    by applying panels to the first n identity columns in reverse.
    """
    from scipy.linalg import lapack,qr
    if (matrix.ndim!=2 or not 0<matrix.shape[1]<=matrix.shape[0]
            or matrix.dtype!=np.complex128 or type(panel) is not int or panel<1):
        raise ValueError("Expected a tall complex128 matrix and positive QR panel size")
    check(cancel)
    n = matrix.shape[1]
    if n<=max(768,panel):
        return qr(matrix,mode='economic',check_finite=False)
    a = np.array(matrix,copy=True,order='F')
    tau = np.empty(n,complex)

    def apply(start,block,first,adjoint):
        width = block.shape[1]
        step = max(16,min(1024,96_000_000//block.size))
        for j in range(first,n,step):
            check(cancel)
            tile = a[start:,j:j+step]
            product,_,info = lapack.zunmqr('L','C' if adjoint else 'N',
                block,tau[start:start+width],tile,64*tile.shape[1]+4160,overwrite_c=1)
            if info:
                raise ValueError("Could not apply a conductor QR panel")
            tile[:] = product

    for i in range(0,n,panel):
        check(cancel)
        stop = min(i+panel,n)
        block,scalars,_,info = lapack.zgeqrf(a[i:,i:stop],lwork=64*(stop-i),overwrite_a=1)
        if info:
            raise ValueError("Could not factor a conductor QR panel")
        tau[i:stop] = scalars
        a[i:,i:stop] = block
        apply(i,block,stop,True)
    check(cancel)
    r = np.triu(a[:n])
    for i in reversed(range(0,n,panel)):
        check(cancel)
        stop = min(i+panel,n)
        block = np.array(a[i:,i:stop],copy=True,order='F')
        a[i:stop,i:] = 0.
        a[stop:,i:stop] = 0.
        indices = np.arange(i,stop)
        a[indices,indices] = 1.
        apply(i,block,i,False)
    return a,r
