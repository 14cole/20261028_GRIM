"""Bounded-memory storage for dense sectors and their left-looking factors."""
from __future__ import annotations

from bisect import bisect_left
import tempfile
import weakref
import numpy as np

from .blocked import blas
from .topology import check


class Files:
    """Acquire all anonymous work files in one scope, including on cancellation."""
    def __init__(self, folder, cancel=None):
        self.folder = folder
        self.cancel = cancel
        self.opened = []

    def new(self):
        f = tempfile.TemporaryFile(dir=self.folder,buffering=0)
        self.opened.append(f)
        return f

    def close(self,start=0):
        while len(self.opened)>start:
            self.opened.pop().close()


def _read(f,a,cancel=None):
    v = memoryview(a).cast('B')
    while v:
        check(cancel)
        count = f.readinto(v[:16<<20])
        if not count:
            raise OSError("Truncated full-wave scratch file")
        v = v[count:]


def _write(f,a,cancel=None):
    v = memoryview(np.ascontiguousarray(a)).cast('B')
    while v:
        check(cancel)
        count = f.write(v[:16<<20])
        if not count:
            raise OSError("Cannot write full-wave scratch file")
        v = v[count:]


class Matrix:
    """C-order matrix on disk. Only selected complete rows enter the working set."""
    dtype = np.dtype(complex)
    def __init__(self,n,files):
        self.shape = n,n
        self.n = n
        self.files = files
        self.fp = files.new()
        self.fp.truncate(n*n*16)
        self.complete = np.zeros(n,bool)

    def __len__(self):
        return self.n

    def put(self,rows,values):
        if (values.shape!=(len(rows),self.n) or values.dtype!=self.dtype or
                np.any(self.complete[rows])):
            raise ValueError("Invalid row scatter into disk sector")
        for i, row in enumerate(rows):
            self.fp.seek(int(row)*self.n*16)
            _write(self.fp,values[i],self.files.cancel)
        self.complete[rows] = True

    def __getitem__(self,sl):
        first,end,stride = sl.indices(self.n)
        if stride!=1 or not self.complete[first:end].all():
            raise ValueError("Cannot read unassembled or out-of-order disk rows")
        self.fp.seek(first*self.n*16)
        data = np.empty((end-first,self.n),complex)
        _read(self.fp,data,self.files.cancel)
        return data

    def columns(self,first,width,dtype,cancel):
        if not self.complete.all():
            raise ValueError("Incomplete disk assembly")
        buf = np.empty(width,complex)
        out = np.empty((self.n,width),dtype=dtype,order='F')
        for i in range(self.n):
            if i%512==0:
                check(cancel)
            self.fp.seek((i*self.n+first)*16)
            _read(self.fp,buf)
            out[i] = buf
        return out


class Factors:
    """Left-looking LU with partial pivots applied as each column panel enters.

    A panel is never rewritten after it is stored. During forward substitution
    apply its swaps immediately before its triangular solve. Future pivots
    therefore need not update earlier panels on disk.
    """
    def __init__(self,matrix,single,width,cancel):
        self.backend = blas(single)
        self.fp = matrix.files.new()
        self.n = len(matrix)
        self.width = width
        self.dtype = self.backend.dtype
        self.stride = self.dtype.itemsize
        self.piv = np.empty(self.n,np.int32)
        self.diagonal = np.empty(self.n)
        self.offsets = list(range(0,self.n,width))
        for start in self.offsets:
            check(cancel)
            size = min(width,self.n-start)
            panel = matrix.columns(start,size,self.dtype,cancel)
            for prior in range(0,start,width):
                self._apply(prior,panel,True,cancel)
            ptr = panel.ctypes.data+start*self.stride
            self.backend.factor(self.n-start,size,ptr,self.n,self.piv,start)
            self.diagonal[start:start+size] = abs(panel[start:start+size].diagonal())
            self.fp.seek(start*self.n*self.stride)
            _write(self.fp,panel.T,cancel)
            del panel

    def _apply(self,start,rhs,lower,cancel):
        check(cancel)
        n = self.n
        size = min(self.width,n-start)
        end = start+size
        data = np.empty((n,size),dtype=self.dtype,order='F')
        self.fp.seek(start*n*self.stride)
        _read(self.fp,data.T,cancel)
        base,target = data.ctypes.data,rhs.ctypes.data
        nb = rhs.shape[1]
        if lower:
            self.backend.swap(nb,target,n,start,end,self.piv)
        offset = self.stride*start
        self.backend.triangular(lower,size,nb,base+offset,n,target+offset)
        lo,hi = (end,n) if lower else (0,start)
        step = max(64,min(4096,320_000_000//(size*nb)))
        for i in range(lo,hi,step):
            check(cancel)
            d = self.stride*i
            self.backend.subtract(min(hi-i,step),nb,size,base+d,n,target+offset,n,target+d,n)

    def solve(self,b,cancel):
        x = np.array(b,dtype=self.dtype,order='F',copy=True)
        if x.ndim!=2 or len(x)!=self.n or not 0<x.shape[1]<2**31:
            raise ValueError("Incorrect right-hand side size")
        for start in self.offsets:
            self._apply(start,x,True,cancel)
        for start in reversed(self.offsets):
            self._apply(start,x,False,cancel)
        return x


class Stored:
    """Reference to one array, possibly in several nonadjacent extents."""
    def __init__(self,spool,a):
        if a.ndim!=2 or a.dtype.hasobject:
            raise ValueError("Scratch storage requires a numeric matrix")
        self.spool = spool
        self.shape = a.shape
        self.dtype = a.dtype
        self.nbytes = a.nbytes
        # A single encoded group has shape (1, 100) and both contiguous
        # flags. Treat such buffers as rows to preserve the group length.
        self.transpose = a.flags.f_contiguous and not a.flags.c_contiguous
        self.spans = spool.allocate(a.nbytes)
        if a.nbytes:
            try:
                source = np.ascontiguousarray(a.T if self.transpose else a)
                self._transfer(source,_write)
            except BaseException:
                self.release()
                raise
        spool.written += a.nbytes

    def __len__(self):
        return self.shape[0]

    def _stored_shape(self,count):
        """Leading physical rows, corresponding to columns for F-order input."""
        shape = self.shape[::-1] if self.transpose else self.shape
        if count is None:
            return shape
        if not isinstance(count,(int,np.integer)) or not 0<=count<=shape[0]:
            raise ValueError("Invalid scratch prefix size")
        return (int(count),shape[1])

    def read(self,count=None):
        if self.spans is None:
            raise ValueError("Attempt to read released scratch storage")
        shape = self._stored_shape(count)
        a = np.empty(shape,self.dtype)
        if a.nbytes:
            self._transfer(a,_read,partial=a.nbytes!=self.nbytes)
        self.spool.loaded += a.nbytes
        return a.T if self.transpose else a

    def _transfer(self,a,action,*,partial=False):
        view = memoryview(a).cast('B')
        cursor = 0
        for offset,length in self.spans:
            if partial:
                if cursor==len(view):
                    break
                length = min(length,len(view)-cursor)
            self.spool.fp.seek(offset)
            action(self.spool.fp,view[cursor:cursor+length],self.spool.cancel)
            cursor += length
        if cursor!=len(view):
            raise ValueError("Incomplete scratch extent list")

    def release(self):
        """Release only after the last read. Never use finalizers to free space."""
        if self.spans is None:
            raise ValueError("Scratch storage was released twice")
        for offset,length in self.spans:
            self.spool.free(offset,length)
        self.spans = None


class _Chunked(Stored):
    """An uncompressed logical array split into bounded encoded chunks."""
    def release(self):
        if self.buffers is None:
            raise ValueError("Scratch storage was released twice")
        for buf in self.buffers:
            buf.release()
        self.buffers = None


class Triangle(_Chunked):
    """Store one triangle of an exactly transpose-symmetric leaf.

    Unlike a Hermitian factor the reflected entries are not conjugated.
    Keep the original precision. LU still receives a complete F-order
    matrix for pivoting. Only the work file uses the triangular layout.
    """
    chunk = 2<<20

    @staticmethod
    def size(a):
        return len(a)*(len(a)+1)//2*a.dtype.itemsize

    def _groups(self):
        cap = self.chunk//self.dtype.itemsize
        start = count = 0
        for j in range(len(self)):
            if count and count+j+1>cap:
                yield start,j,count
                start,count = j,0
            count += j+1
        if count:
            yield start,len(self),count

    def __init__(self,spool,a):
        if (a.ndim!=2 or len(a)!=a.shape[1] or
                a.dtype not in (np.complex64,np.complex128) or
                len(a)*a.dtype.itemsize>self.chunk):
            raise ValueError("A triangular scratch block must be a square complex leaf")
        if self.size(a)>spool.room:
            raise ValueError("Triangular temporary data exceeded the planned disk space")
        self.spool = spool
        self.shape,self.dtype,self.nbytes = a.shape,a.dtype,a.nbytes
        self.buffers = []
        try:
            for start,end,count in self._groups():
                check(spool.cancel)
                data = np.empty((1,count),self.dtype)
                pos = 0
                for j in range(start,end):
                    if not np.array_equal(a[:j,j],a[j,:j]):
                        raise ValueError("Triangular storage requires exact transpose symmetry")
                    data[0,pos:pos+j+1] = a[:j+1,j]
                    pos += j+1
                self.buffers.append(Stored(spool,data))
                del data
        except BaseException:
            self.release()
            raise
        spool.triangle_raw += a.nbytes
        spool.triangle_size += self.size(a)

    def read(self):
        if self.buffers is None:
            raise ValueError("Attempt to read released scratch storage")
        a = np.empty(self.shape,self.dtype,order='F')
        for buf,(start,end,_) in zip(self.buffers,self._groups(),strict=True):
            check(self.spool.cancel)
            data = buf.read()[0]
            pos = 0
            for j in range(start,end):
                a[:j+1,j] = data[pos:pos+j+1]
                a[j,:j] = data[pos:pos+j]
                pos += j+1
            del data
        return a


class Packed(_Chunked):
    """Bounded conversion to signed 24-bit components on the work file.

    nbytes always counts the full array read into memory. Each underlying
    byte buffer has its own exact extents in the ordinary spool. The last
    group is zero padded and every preceding group has 32 real samples.
    """
    chunk = 1<<20

    @staticmethod
    def size(a):
        return ((a.size+15)//16)*100

    def __init__(self,spool,a):
        from .native import library
        if (a.ndim!=2 or a.dtype!=np.complex64 or
                not (a.flags.c_contiguous or a.flags.f_contiguous)):
            raise ValueError("Packing needs a contiguous single-precision complex matrix")
        if self.size(a)>spool.room:
            raise ValueError("Packed temporary data exceeded the planned disk space")
        self.spool = spool
        self.shape,self.dtype,self.nbytes = a.shape,a.dtype,a.nbytes
        self.transpose = a.flags.f_contiguous and not a.flags.c_contiguous
        self.buffers = []
        data = a.ravel(order='K').view(np.float32)
        largest = 0.
        try:
            for i in range(0,len(data),self.chunk):
                check(spool.cancel)
                part = data[i:i+self.chunk]
                block = np.empty(((len(part)+31)//32,100),np.uint8)
                err = library().fw_pack24(len(part),part.ctypes.data,block.ctypes.data)
                if not 0.<=err<=4.1e-7:
                    raise ValueError("Scratch precision check failed. Disable pack_scratch")
                largest = max(largest,err)
                self.buffers.append(Stored(spool,block))
                del block
        except BaseException:
            self.release()
            raise
        spool.pack_raw += a.nbytes
        spool.pack_size += self.size(a)
        spool.pack_error = max(spool.pack_error,largest)

    def read(self,count=None):
        from .native import library
        if self.buffers is None:
            raise ValueError("Attempt to read released scratch storage")
        shape = self._stored_shape(count)
        a = np.empty(shape,self.dtype)
        data = a.ravel(order='K').view(np.float32)
        for i,buf in enumerate(self.buffers):
            check(self.spool.cancel)
            part = data[i*self.chunk:(i+1)*self.chunk]
            if not len(part):
                break
            # The last group may also contain values beyond this prefix.
            # Keep its original scale and decode only the requested entries.
            block = buf.read((len(part)+31)//32)
            if library().fw_unpack24(len(part),block.ctypes.data,part.ctypes.data):
                raise ValueError("Invalid packed scratch block")
            del block
        return a.T if self.transpose else a


class Spool:
    """One bounded work file. Reuse consumed strips before extending it.

    All operations are serialized on the assembling thread. Free intervals
    are kept sorted and coalesced. Splitting a request across holes makes
    the space limit independent of fragmentation and symmetry-sector order.
    """
    def __init__(self,files,limit):
        self.fp = files.new()
        self.cancel = files.cancel
        self.end = 0
        self.limit = limit
        self.holes = []
        self.live = self.loaded = self.written = self.reused = 0
        self.pack_raw = self.pack_size = 0
        self.triangle_raw = self.triangle_size = 0
        self.pack_error = 0.
        self.waves = None

    @property
    def room(self):
        return self.limit-self.live

    def allocate(self,size):
        if size<0 or size>self.room:
            raise ValueError("Compressed temporary data exceeded the planned disk space. "
                             "Use more memory or reduce resolution")
        remaining = size
        spans = []
        while remaining and self.holes:
            offset,end = self.holes.pop()
            take = min(remaining,end-offset)
            if take<end-offset:
                self.holes.append((offset,end-take))
            spans.append((end-take,take))
            remaining -= take
        self.reused += size-remaining
        if remaining:
            spans.append((self.end,remaining))
            self.end += remaining
        self.live += size
        return spans

    def free(self,offset,length):
        start,stop = offset,offset+length
        j = bisect_left(self.holes,(offset,))
        if (length<=0 or offset<0 or stop>self.end or
                (j and self.holes[j-1][1]>start) or
                (j<len(self.holes) and self.holes[j][0]<stop)):
            raise ValueError("Overlapping or invalid free scratch interval")
        if j<len(self.holes) and self.holes[j][0]==stop:
            stop = self.holes.pop(j)[1]
        if j and self.holes[j-1][1]==start:
            j -= 1
            start = self.holes.pop(j)[0]
        self.holes.insert(j,(start,stop))
        self.live -= length

    def report(self):
        stats = dict(peak_bytes=self.end,written_bytes=self.written,read_bytes=self.loaded,
                     reused_bytes=self.reused,live_bytes=self.live)
        if self.pack_raw:
            stats.update(pack_input_bytes=self.pack_raw,pack_output_bytes=self.pack_size,
                         pack_relative_error=self.pack_error)
        if self.triangle_raw:
            stats.update(triangle_input_bytes=self.triangle_raw,triangle_output_bytes=self.triangle_size)
        return stats

    def put(self,a):
        return None if a is None else Stored(self,a)


class WaveStore:
    """Cache incident and receive arrays in free space.

    Consumed matrix strips can be reused. Entries that would exceed
    the cap are evaluated directly. Reciprocity often makes the receive
    array identical to the illumination for monostatic reactions.
    """
    def __init__(self,spool,source,stats):
        self.spool,self.source,self.stats = spool,source,stats
        if spool.waves is not None:
            raise ValueError("Only one wave cache can use a given work file")
        # The solver owns the cache. Avoid retaining the excitation closure
        # through the spool after cancellation or a failed factorization.
        spool.waves = weakref.proxy(self)
        self.index = {}
        self.live = 0
        stats.wave_cache = dict(bytes=0,hits=0,computed=0)

    def __call__(self,sl):
        from time import perf_counter
        key = (sl.start,sl.stop)
        report = self.stats.wave_cache
        if key in self.index:
            start = perf_counter()
            p,q = self.index[key]
            b = p.read()
            w = b if q is None else q.read()
            report['hits'] += 1
            self.stats.record('wave_read',start)
            return b,w
        b,w = self.source(sl)
        report['computed'] += 1
        size = b.nbytes+(w.nbytes if b is not w else 0)
        if size<=self.spool.room:
            start = perf_counter()
            self.index[key] = self.spool.put(b),self.spool.put(None if b is w else w)
            self.live += size
            report['bytes'] = max(report['bytes'],self.live)
            self.stats.record('wave_write',start)
        return b,w

    def _drop(self):
        _,(p,q) = self.index.popitem()
        size = p.nbytes
        p.release()
        if q is not None:
            size += q.nbytes
            q.release()
        self.live -= size
        return size

    def make_room(self,needed):
        """Discard replaceable waves only when the requested block can fit."""
        if self.live+self.spool.room<needed:
            return
        report = self.stats.wave_cache
        while self.spool.room<needed:
            check(self.spool.cancel)
            freed = self._drop()
            report['evictions'] = report.get('evictions',0)+1
            report['evicted_bytes'] = report.get('evicted_bytes',0)+freed

    def release(self):
        while self.index:
            self._drop()
        self.spool.waves = None


class FactorStore:
    """Move completed subfactors to the same bounded file on demand.

    During a multiply or a triangular substitution only one displaced
    array is read back at a time. Retain space for the largest such
    transfer. Smaller subtrees are completed first, so their blocks
    provide space before the larger parent joins are formed.
    """
    def __init__(self,spool):
        from collections import deque,OrderedDict
        self.spool = spool
        self.pending = deque()
        self.waiting = OrderedDict()
        self.inactive = self.deferred = 0
        self.displaced = []
        self.size = 0
        self.largest = 0

    @property
    def savings(self):
        return self.size-self.largest+self.inactive

    def hold(self,corners):
        # The outermost corners will not be used until all descendants
        # have been factored. Prefer them to repeatedly accessed factors.
        for p in corners:
            for key in ('q','v'):
                self.waiting[id(p),key] = (p,key)

    def activate(self,corners):
        # Charge every deferred array before restoring any of them.
        for p in corners:
            for key in ('q','v'):
                self.waiting.pop((id(p),key),None)
                a = getattr(p,key)
                if isinstance(a,Stored):
                    self.inactive -= a.nbytes

    def register(self,factor):
        # Keep pivots and the small Schur products resident. Register
        # only this node's own arrays, never a child a second time.
        for key in ('lu','y1','y2','v1','v2'):
            a = getattr(factor,key,None)
            if a is not None and a.nbytes>=4096:
                self.pending.append((factor,key))

    def fit(self,proposed,limit):
        while proposed-self.savings>limit and (self.waiting or self.pending):
            corner = bool(self.waiting)
            obj,key = self.waiting.popitem(last=False)[1] if corner else self.pending.popleft()
            a = getattr(obj,key)
            if a.nbytes>limit:
                continue
            if a.nbytes>self.spool.room and self.spool.waves is not None:
                self.spool.waves.make_room(a.nbytes)
            if a.nbytes>self.spool.room:
                continue
            p = self.spool.put(a)
            setattr(obj,key,p)
            if corner:
                self.inactive += p.nbytes
                self.deferred += p.nbytes
            else:
                self.displaced.append(p)
                self.size += p.nbytes
                self.largest = max(self.largest,p.nbytes)
            del a
        return proposed-self.savings

    def release(self):
        if self.inactive or self.waiting:
            raise ValueError("Unfinished deferred matrix blocks")
        for p in self.displaced:
            p.release()
        self.pending.clear()
        self.displaced.clear()
