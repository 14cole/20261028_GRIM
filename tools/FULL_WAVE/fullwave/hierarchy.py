"""Stream reduced rows to a hierarchical off-diagonal low-rank factorization.

No full square input is required. Each leaf receives complete rows and
contributes one rectangular piece to every off-diagonal ancestor. A second
range approximation combines the pieces across leaves. A separate signed
row projection of the uncompressed operator checks solved currents.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from time import perf_counter

import numpy as np
from scipy.sparse import csr_matrix

from .assembly import reduce_rows
from .disk import FactorStore, Packed, Spool, Stored, Triangle
from .lowrank import Dense, Join, Responses, SymmetricJoin, approximate
from .blocked import product
from .topology import check


PROBES = 64


class FactorProfile:
    """Charge each interval to one operation and count finished tree nodes.

    The count describes structure, not fraction of time. A dense fallback
    completes its entire subtree. An internal node completes only after
    both child factors and their low-rank correction are ready.
    """
    def __init__(self,root,stats):
        self.stats = stats
        self.n = root.n
        self.total = 2*sum(1 for _ in root.leaves())-1
        self.done = self.dense = self.largest = self.joins = 0
        self.times = dict(combine=0.,expand=0.,lu=0.,join=0.,transfer=0.)
        self.stage = 'transfer'
        self.start = self.last = perf_counter()

    def enter(self,stage):
        now = perf_counter()
        self.times[self.stage] += now-self.last
        self.last,self.stage = now,stage

    def notify(self):
        if self.stats.progress:
            self.stats.notify(f"Factor {self.stage}, finished tree nodes",self.done,self.total)

    def complete(self,leaf=None):
        if leaf is None:
            self.done += 1
            self.joins += 1
        else:
            self.done += 2*sum(1 for _ in leaf.leaves())-1
            self.dense += 1
            self.largest = max(self.largest,leaf.n)
        self.notify()
        self.enter('transfer')

    def finish(self,factor):
        self.enter('transfer')
        if self.done!=self.total:
            raise ValueError("Incomplete hierarchical factor tree")
        self.stats.factor_detail.append(dict(size=self.n,planned_nodes=self.total,
            dense_blocks=self.dense,largest_dense=self.largest,joins=self.joins,
            largest_rank=factor.largest_rank,bytes=factor.bytes,seconds=self.last-self.start,
            times=self.times))


class Budget:
    """Count persistent hierarchy arrays and reserve temporary work before use."""
    def __init__(self,limit):
        self.limit = limit
        self.phase = 'assembly'
        self.high_water = {}
        self.bytes = self.peak = 0
        self.compressed = self.dense = self.rank = 0
        self.remainder = 0.
        self.row_interpolation = dict(attempts=0,accepted=0,seconds=0.,maximum_error=0.)
        self.responses = dict(attempts=0,accepted=0,memory_skips=0,input_columns=0,solved_columns=0,
                              projection_s=0.,lift_s=0.,maximum_error=0.)
        self.reciprocal = dict(attempts=0,memory_skips=0,fallbacks=0,saved_bytes=0,
                               maximum_residual=0.,maximum_growth=0.)
        self.store = None
        self.profile = None
        self.factor_disk = dict(bytes=0,arrays=0,largest_bytes=0,deferred_bytes=0)

    @property
    def room(self):
        extra = self.store.savings if self.store else 0
        return self.limit-self.bytes+extra

    def start_factor(self,spool):
        if self.store is not None:
            raise ValueError("Release the previous sector before factoring another sector")
        if spool is not None:
            self.store = FactorStore(spool)

    def register(self,factor):
        if self.store is not None:
            self.store.register(factor)
        return factor

    def finish_factor(self,factor):
        if hasattr(factor,'release_matrix'):
            factor.release_matrix()
        if self.store is not None:
            log = self.factor_disk
            log['bytes'] += self.store.size
            log['arrays'] += len(self.store.displaced)
            log['largest_bytes'] = max(log['largest_bytes'],self.store.largest)
            log['deferred_bytes'] += self.store.deferred
            self.store.release()
            self.store = None
        self.add(-factor.bytes)

    def enter(self,phase,limit):
        self.limit,self.phase = limit,phase
        self.need(0)

    def need(self,extra):
        if self.profile is not None:
            self.profile.notify()
        proposed = self.bytes+int(extra)
        if self.store is not None:
            proposed = self.store.fit(proposed,self.limit)
        self.peak = max(self.peak,proposed)
        self.high_water[self.phase] = max(self.high_water.get(self.phase,0),proposed)
        if proposed>self.limit:
            raise ValueError(f"Adaptive low-rank blocks exceeded the working memory estimate in {self.phase}. "
                             f"Need {proposed:,} bytes for blocks with {self.limit:,} available. "
                             "Try smaller leaves, more RAM or a local scratch directory")

    def add(self,value):
        self.need(value)
        self.bytes += int(value)

    def record(self,rank,error):
        self.compressed += 1
        self.remainder = max(self.remainder,error)
        self.rank = max(self.rank,rank)


@dataclass
class Settings:
    dtype: object
    tolerance: float
    leaf: int
    batch: int
    budget: Budget
    cancel: object
    spool: Spool | None = None
    symmetric: bool = False
    retain_limit: int = 0
    retained_bytes: int = 0
    pack_scratch: bool = False
    regional: bool = False
    compress_joins: bool = False
    factor_tolerance: float | None = None

    def store(self,a,*,diagonal=False):
        if a is None:
            return None
        if self.spool is not None:
            pack = (self.pack_scratch and not diagonal and a.dtype==np.complex64 and
                    (a.flags.c_contiguous or a.flags.f_contiguous) and Packed.size(a)<a.nbytes)
            triangular = self.symmetric and diagonal
            amount = Triangle.size(a) if triangular else (Packed.size(a) if pack else a.nbytes)
            if self.retain_limit<=0 or amount<=self.spool.room:
                if triangular:
                    return Triangle(self.spool,a)
                return Packed(self.spool,a) if pack else self.spool.put(a)
            # A hard scratch cap applies to the work file, not to the
            # sum of file and RAM. A whole block can stay resident as
            # long as it is charged in every subsequent phase.
            if self.budget.bytes+a.nbytes>self.retain_limit:
                raise ValueError("Compressed blocks exceeded both the planned disk space "
                                 "and the RAM allowance. Increase scratch_gb or reduce resolution")
            self.retained_bytes += a.nbytes
            if not a.flags.owndata:
                a = a.copy(order='K')
        self.budget.add(a.nbytes)
        return a

    @property
    def itemsize(self):
        return np.dtype(self.dtype).itemsize


def _array(a):
    return a.read() if isinstance(a,Stored) else a


def _memory(a):
    return a.nbytes if isinstance(a,np.ndarray) else 0


def _release(a):
    if isinstance(a,Stored):
        a.release()


@dataclass
class Piece:
    # Q is the identity on a dense strip.
    q: np.ndarray | Stored | None
    v: np.ndarray | Stored
    # A retained rank for an approximate inverse at a specific tolerance.
    # Never used to shorten an operator product or a full-accuracy merge.
    width_hint: tuple[float,int] | None = None

    @property
    def n(self):
        return len(self.q) if self.q is not None else len(self.v)

    @property
    def bytes(self):
        return self.v.nbytes+(self.q.nbytes if self.q is not None else 0)

    @property
    def ram(self):
        return _memory(self.q)+_memory(self.v)

    def full(self):
        return _array(self.v) if self.q is None else product(_array(self.q),_array(self.v))

    def discard(self):
        _release(self.q)
        _release(self.v)


def reduce_piece(a,settings):
    budget = settings.budget
    m,n = a.shape
    limit = int(.78*m*n/(m+n))
    budget.need(a.nbytes*3)
    result = None
    if limit>=32:
        result = approximate(a,settings.tolerance*.45,limit,settings.cancel,
                             batch=min(settings.batch,max(32,limit)))
    if result is None:
        budget.dense += 1
        piece = Piece(None,np.array(a,order='C',copy=True))
    else:
        q,v,error = result
        piece = Piece(q,v)
        budget.record(len(v),error)
    return Piece(settings.store(piece.q),settings.store(piece.v))


def compact_piece(q,data,cfg,info):
    """Compress a projected row interpolant without expanding its physical rows.

    Each sector sees a different signed sum of the same source columns.
    Its rank can be far below the rank needed to describe all sectors.
    Q has orthonormal columns from disjoint economic QR factorizations.
    Hence the Frobenius residual can be measured before multiplying by Q.
    """
    m,k = q.shape
    n = data.shape[1]
    original = min(m*n,k*(m+n))
    limit = int(.76*original/(m+n))
    if limit<20:
        return None
    work = (data.size+2*limit*(k+n)+max(32*k,m*limit))*cfg.itemsize
    if work>cfg.budget.room:
        return None
    cfg.budget.need(work)
    result = approximate(data,cfg.tolerance*.40,limit,cfg.cancel,batch=32)
    if result is None:
        return None
    basis,right,error = result
    left = np.asfortranarray(product(q,basis,cfg.cancel))
    cfg.budget.record(len(right),error)
    info['compacted'] += 1
    info['compact_input_bytes'] += original*cfg.itemsize
    info['compact_output_bytes'] += left.nbytes+right.nbytes
    info['compact_remainder'] = max(info['compact_remainder'],error)
    return Piece(cfg.store(left),cfg.store(right))


def combine(pieces,settings,*,depth=0,storage_limit=None):
    """Combine compressed strips without expanding the original rectangle.

    With a storage limit, make a single, optional attempt on disk. Do
    not consume a single input unless the new block fits both budgets.
    A skipped or failed attempt can still follow the normal factor path.
    """
    budget = settings.budget
    optional = storage_limit is not None
    if optional and (len(pieces)<2 or settings.spool is None):
        return None
    if len(pieces)==1:
        p = pieces.pop()
        budget.add(p.bytes-p.ram)
        result = Piece(_array(p.q),_array(p.v))
        p.discard()
        return result
    m = sum(p.n for p in pieces)
    rows = sum(len(p.v) for p in pieces)
    width = pieces[0].v.shape[1]
    sz = settings.itemsize
    limit = min(int(.82*m*width/(m+width)),int(.86*rows))
    read = max((p.v.nbytes for p in pieces if isinstance(p.v,Stored)),default=0)
    if optional:
        # Restrict the rank before entering the projection. Bound the
        # stack plus input, the sketch and its concatenation, and the
        # final lifting products separately. No recursion or dense
        # fallback may change the original strips on this path.
        cap = int(budget.room)//sz
        if rows*width*sz+read>budget.room:
            return None
        extra_q = max((p.q.nbytes for p in pieces if isinstance(p.q,Stored)),default=0)
        largest = max(p.n for p in pieces)
        limit = min(limit,int(storage_limit)//(sz*(m+width)),
                    (cap-rows*width-settings.batch*rows)//(2*(width+rows)),
                    (cap-extra_q//sz)//(m+width+rows+largest))
        if limit<=32:
            return None
    first = min(limit,settings.batch+settings.batch//2)
    preview = rows*width+max(max(len(p.v)*width for p in pieces),
                             2*first*(width+rows)+min(limit,settings.batch)*rows)
    # When the stack and a batch and a half exceed the live allowance,
    # combine disjoint halves first. Leave the underlying strips on disk
    # until needed. Each half is itself a legal piece for dense fallback.
    subdivide = not optional and depth<3 and len(pieces)>2 and preview*sz>budget.room
    if subdivide:
        cut = len(pieces)//2
        left,right = pieces[:cut],pieces[cut:]
        pieces.clear()
        for side in (left,right):
            merged = combine(side,settings,depth=depth+1)
            if merged is None:
                pieces.extend(side)
            else:
                pieces.append(merged)
                del merged
            side.clear()
        rows = sum(len(p.v) for p in pieces)
        limit = min(int(.82*m*width/(m+width)),int(.86*rows))
    # Per-path tolerance for extra levels. The ordinary one-pass route
    # retains the original tolerance and rank selection.
    ratio = (.25,.15,.085,.05)[depth] if subdivide or depth else .45
    # Work on a single F-order stack. Never hold two copies of a large
    # stack plus the original strips, even if compression fails.
    def restore():
        start = 0
        for p in pieces:
            check(settings.cancel)
            stacked[start:start+len(p.v)] = _array(p.v)
            start += len(p.v)
    if subdivide:
        read = max((p.v.nbytes for p in pieces if isinstance(p.v,Stored)),default=0)
    budget.need(rows*width*sz+read)
    stacked = np.empty((rows,width),settings.dtype,order='F')
    restore()
    approx = None
    if limit>32 and 192<=rows<=4096 and width>=8*rows:
        from .interpolation import interpolate,workspace
        # A rejected trial leaves the complete stack intact. Try only
        # where the conservative QR and verification workspace fits.
        need = workspace(rows,width,settings.dtype,limit)
        if need<=budget.room:
            budget.need(need)
            log = budget.row_interpolation
            log['attempts'] += 1
            started = perf_counter()
            approx = interpolate(stacked,settings.tolerance*ratio,limit,settings.cancel)
            log['seconds'] += perf_counter()-started
            if approx is not None:
                log['accepted'] += 1
                log['maximum_error'] = max(log['maximum_error'],approx[2])
    if limit>32 and approx is None:
        approx = approximate(stacked,settings.tolerance*ratio,limit,settings.cancel,
                             batch=settings.batch,consume=True,reserve=budget.need,
                             allowance=budget.room)
    if approx is None:
        if optional or rows*(m+width)>.94*m*width:
            return None
        if limit>32:
            restore()
        basis = None
        v = stacked
    else:
        basis,v,error = approx
        budget.record(len(v),error)
    del stacked
    # A stored Q must be loaded before multiplying it. An in-memory
    # sub-merge is already charged in the persistent block count.
    extra = max((p.q.nbytes if isinstance(p.q,Stored) else 0)+p.n*len(v)*sz for p in pieces)
    budget.need((m*len(v)+v.size+rows*len(v))*sz+extra)
    q = np.zeros((m,len(v)),dtype=settings.dtype,order='F')
    lo = row = 0
    for part in pieces:
        check(settings.cancel)
        target = slice(lo,lo+part.n)
        source = slice(row,row+len(part.v))
        if basis is None:
            if part.q is None:
                coords = np.arange(part.n)
                q[lo+coords,row+coords] = 1.
            else:
                q[target,source] = _array(part.q)
        else:
            q[target] = basis[source] if part.q is None else product(_array(part.q),basis[source],settings.cancel)
        lo += part.n
        row += len(part.v)
    merged = Piece(q,v)
    budget.add(merged.bytes-sum(p.ram for p in pieces))
    for part in pieces:
        part.discard()
    pieces.clear()
    return merged


def close_strips(parts,count,cfg,record,*,partial=False):
    """Replace a suffix by its smaller disk representation when possible."""
    if cfg.spool is None or count<2:
        return
    candidate = parts[-count:]
    # A replacement must fit on disk after releasing its inputs. Once
    # the cap is binding, defer mixed disk/RAM merges to factorization.
    if any(p.ram for p in candidate):
        return
    initial = sum(p.bytes for p in candidate)
    record['attempts'] += 1
    # The new pair is contiguous. Reserve the worst-case two partial
    # groups, even if none of the original arrays needed padding.
    capacity = int(.96*initial)
    if cfg.pack_scratch:
        capacity = min(capacity,initial-256)
        if capacity<=0:
            return
    out = combine(candidate,cfg,depth=1 if partial else 0,storage_limit=capacity)
    if out is None:
        return
    cfg.budget.add(-out.bytes)
    # combine() has released all original extents. Even a file that
    # was completely full has room for this smaller replacement.
    parts[-count:] = [Piece(cfg.store(out.q),cfg.store(out.v))]
    record['completed'] += 1
    record['partial'] += int(partial)
    record['input_bytes'] += initial
    record['output_bytes'] += out.bytes


class Node:
    def __init__(self,lo,hi,depth,cuts=None):
        self.lo,self.hi = lo,hi
        self.n = hi-lo
        self.mid = (hi+lo)//2
        self.upper = []
        self.lower = []
        self.diag = None
        if depth==0:
            self.children = None
        elif cuts is None:
            self.children = (Node(lo,self.mid,depth-1),Node(self.mid,hi,depth-1))
        else:
            i = len(cuts)//2
            self.mid = int(cuts[i])
            self.children = (Node(lo,self.mid,depth-1,cuts[:i+1]),Node(self.mid,hi,depth-1,cuts[i:]))

    def leaves(self):
        if self.children:
            for child in self.children:
                yield from child.leaves()
        else:
            yield self

    def put(self,start,rows,cfg):
        if not self.children:
            if self.lo!=start or self.n!=len(rows):
                raise ValueError("Noncontiguous hierarchy leaf")
            self.diag = cfg.store(np.array(rows[:,self.lo:self.hi],order='F',copy=True),diagonal=True)
        elif start<self.mid:
            self.upper.append(reduce_piece(rows[:,self.mid:self.hi],cfg))
            self.children[0].put(start,rows,cfg)
        else:
            self.lower.append(reduce_piece(rows[:,self.lo:self.mid],cfg))
            self.children[1].put(start,rows,cfg)

    def unpack(self,dst,cfg):
        if self.children is None:
            dst[:] = _array(self.diag)
            cfg.budget.add(-_memory(self.diag))
            _release(self.diag)
            self.diag = None
            return
        k = self.mid-self.lo
        self.children[0].unpack(dst[:k,:k],cfg)
        self.children[1].unpack(dst[k:,k:],cfg)
        for parts,target in ((self.upper,dst[:k,k:]),(self.lower,dst[k:,:k])):
            if cfg.symmetric and parts is self.lower:
                target[:] = dst[:k,k:].T
                continue
            lo = 0
            for p in parts:
                check(cfg.cancel)
                target[lo:lo+p.n] = p.full()
                lo += p.n
                cfg.budget.add(-p.ram)
                p.discard()
            parts.clear()

    def dense(self,cfg):
        profile = cfg.budget.profile
        if profile is not None:
            profile.enter('expand')
        if self.children is None:
            cfg.budget.need(self.n**2*cfg.itemsize-_memory(self.diag)+self.n*4)
            a = _array(self.diag)
            cfg.budget.add(-_memory(self.diag))
            _release(self.diag)
            self.diag = None
        else:
            # The largest expanded off-diagonal block fits a quarter
            # of this panel. Allow another quarter for its inputs.
            cfg.budget.need(1.5*self.n**2*cfg.itemsize+self.n*4)
            a = np.empty((self.n,self.n),dtype=cfg.dtype,order='F')
            self.unpack(a,cfg)
        if profile is not None:
            profile.enter('lu')
        fact = None
        if cfg.symmetric:
            from .reciprocal import attempt
            fact = attempt(a,cfg.budget,cfg.cancel,regional=cfg.regional)
        if fact is None:
            fact = Dense(a,cfg.cancel,consume=True)
        del a
        if profile is not None:
            profile.complete(self)
        cfg.budget.add(fact.bytes)
        return cfg.budget.register(fact)

    def descendants(self,cfg,*corners):
        """Let the outer coupling matrices leave RAM while factoring children."""
        if cfg.budget.profile is not None:
            cfg.budget.profile.enter('transfer')
        store = cfg.budget.store
        if store is not None:
            store.hold(corners)
        a,b = [child.factor(cfg) for child in self.children]
        if store is not None:
            store.activate(corners)
            cfg.budget.need(0)
            for p in corners:
                for key in ('q','v'):
                    data = getattr(p,key)
                    if isinstance(data,Stored):
                        setattr(p,key,data.read())
                        data.release()
        return a,b

    def factor(self,cfg):
        check(cfg.cancel)
        if self.children is None:
            return self.dense(cfg)
        profile = cfg.budget.profile
        if profile is not None:
            profile.enter('combine')
        for parts in ((self.upper,) if cfg.symmetric else (self.upper,self.lower)):
            piece = combine(parts,cfg)
            if piece is not None:
                parts.append(piece)
            if piece is None or piece.q is None:
                return self.dense(cfg)
        if cfg.symmetric:
            upper = self.upper[0]
            r = len(upper.v)
            if r*self.n+3*r*r>.32*self.n**2:
                return self.dense(cfg)
            a,b = self.descendants(cfg,upper)
            # Form the first inner product and release its original
            # basis before the second inverse image is allocated.
            width = max(r,a.largest_rank,b.largest_rank)
            original = upper.bytes
            base = (max(a.n,b.n)*r+7*r*width)*cfg.itemsize
            cfg.budget.need(base)
            if profile is not None:
                profile.enter('join')
            if cfg.compress_joins:
                tol = min(2.e-6,.2*cfg.tolerance)
                helper = Responses(cfg.budget,base,tol,cfg.cancel)
                combined = SymmetricJoin(a,b,upper,cfg.cancel,helper)
            else:
                combined = SymmetricJoin(a,b,upper,cfg.cancel)
            if profile is not None:
                profile.complete()
            cfg.budget.add(combined.bytes-a.bytes-b.bytes-original)
            self.upper.clear()
            return cfg.budget.register(combined)
        upper,lower = self.upper[0],self.lower[0]
        r,s = len(upper.v),len(lower.v)
        budget = cfg.budget
        if (r+s)*self.n+2*r*s+r*r>.52*self.n**2:
            return self.dense(cfg)
        a,b = self.descendants(cfg,upper,lower)
        # A Fortran-order U becomes the inverse image in place. Only a
        # noncontiguous U needs a second copy. The two solves are serial.
        # Bound their temporary Schur products and the new inner arrays.
        copies = sum(p.q.nbytes for p in (upper,lower) if not p.q.flags.f_contiguous)
        width = max(r,s,a.largest_rank,b.largest_rank)
        budget.need(copies+7*max(r,s)*width*cfg.itemsize)
        if profile is not None:
            profile.enter('join')
        combined = Join(a,b,(upper.q,upper.v),(lower.q,lower.v),cfg.cancel,consume=True)
        if profile is not None:
            profile.complete()
        budget.add(combined.bytes-a.bytes-b.bytes-upper.bytes-lower.bytes)
        self.upper.clear()
        self.lower.clear()
        return cfg.budget.register(combined)


class Hierarchy:
    """One symmetry matrix in spatial order, backed by compressed row pieces."""
    def __init__(self,order,cfg,seed=9271,*,cuts=None,witness=None):
        self.order = order
        self.weight = None
        self.cfg = cfg
        n = len(order)
        depth = max(0,math.ceil(math.log2(n/cfg.leaf)))
        if cuts is not None:
            depth = round(math.log2(len(cuts)-1))
            if (len(cuts)!=1+(1<<depth) or cuts[0]!=0 or cuts[-1]!=n or
                    np.any(np.diff(cuts)<=0)):
                raise ValueError("Invalid hierarchy leaf boundaries")
        self.root = Node(0,n,depth,cuts)
        self.stream = self.root.leaves()
        self.current = next(self.stream) if cuts is None else None
        self.offset = 0
        self.buffer = np.empty((math.ceil(n/(1<<depth)),n),cfg.dtype) if cuts is None else None
        rng = np.random.default_rng(seed)
        # The sketch for checking the solve is independent of compression.
        indices = np.arange(n) if witness is None else np.flatnonzero(witness)
        if not len(indices):
            raise ValueError("No independent matrix rows for checking the solution")
        row = rng.permutation(len(indices))%PROBES
        weights = rng.choice([-1.,1.],len(indices))*np.sqrt(n/len(indices))
        self.test = csr_matrix((weights,(row,indices)),shape=(PROBES,n))
        self.sketch = np.zeros((PROBES,n),complex)
        self.shape = (n,n)

    def __len__(self):
        return len(self.order)

    def put(self,start,data):
        if start!=self.offset or data.shape[1]!=len(self):
            raise ValueError("Out-of-order hierarchy assembly")
        self.sketch += self.test[:,start:start+len(data)] @ data
        while len(data):
            check(self.cfg.cancel)
            leaf = self.current
            if leaf is None:
                raise ValueError("Too many hierarchy rows")
            k = min(leaf.hi-self.offset,len(data))
            r = self.offset-leaf.lo
            self.buffer[r:r+k] = data[:k]
            self.offset += k
            data = data[k:]
            if self.offset==leaf.hi:
                self.root.put(leaf.lo,self.buffer[:leaf.n],self.cfg)
                self.current = next(self.stream,None)
                if self.current is None:
                    self.buffer = None

    def factor(self,stats,cancel):
        if self.current is not None:
            raise ValueError("Incomplete hierarchy")
        if self.cfg.factor_tolerance is not None:
            from .correction import prepare
            return prepare(self,stats,cancel,self.cfg.factor_tolerance,Hierarchy._factor)
        return self._factor(stats,cancel)

    def _factor(self,stats,cancel):
        start = perf_counter()
        self.cfg.budget.start_factor(self.cfg.spool)
        profile = self.cfg.budget.profile = FactorProfile(self.root,stats)
        try:
            factor = self.root.factor(self.cfg)
            profile.finish(factor)
        finally:
            self.cfg.budget.profile = None
        stats.record('factor',start)
        stats.minimum_pivot = min(stats.minimum_pivot,factor.pivot)
        stats.hierarchy_bytes += factor.bytes
        stats.factors.append('hierarchical-'+np.dtype(self.cfg.dtype).name)
        return factor

    def solve(self,rhs,stats,cancel,factor=None):
        temporary = factor is None
        if temporary:
            factor = self.factor(stats,cancel)
        start = perf_counter()
        b = rhs[self.order]
        if self.weight is not None:
            b *= self.weight[:,None]
        y = np.empty_like(b,order='F')
        for lo in range(0,b.shape[1],128):
            check(cancel)
            sl = slice(lo,lo+128)
            y[:,sl] = factor.solve(b[:,sl],cancel)
        stats.solved_columns += rhs.shape[1]
        stats.record('solve',start)
        if temporary:
            self.cfg.budget.finish_factor(factor)
        del factor
        start = perf_counter()
        denom = np.maximum(np.linalg.norm(b,axis=0),1.e-100)
        e = np.linalg.norm(product(self.sketch,y,cancel)-self.test@b,axis=0)/denom
        err = float(np.max(e))
        if not np.isfinite(err) or err>max(2.e-4,5*self.cfg.tolerance):
            raise ValueError(f"Hierarchical solve failed the projected residual check ({err:.3g}). "
                             "Tighten the rank tolerance or use double precision or dense LU")
        stats.residual = max(stats.residual,err)
        stats.record('residual',start)
        out = np.empty_like(y)
        out[self.order] = y
        return out


def plan(n,sizes,looks,threads,precision,tolerance,leaf,limit,spill=False,*,axial_rows=0,
         symmetric=False,pack_scratch=False,factor_tolerance=None):
    dtype = np.complex128 if precision=='double' or tolerance<2.e-6 else np.complex64
    item = np.dtype(dtype).itemsize
    peak = max(sizes)
    # The working reserve is independent of how many ranks are retained.
    # Outputs, projection slabs, wave fields, solve right-hand sides, maps,
    # native work arrays, one input leaf per sector and the residual sketches.
    width = min(n,2048,max(64,8_388_608//n))
    resident = 100e6+600*n*threads+16*PROBES*sum(sizes)
    if pack_scratch or (symmetric and spill):
        resident += 4<<20
    chunk = min(looks,max(8,min(96,6_000_000//n))) if spill else looks
    waves = 2*chunk*n*2*16
    leaves = [math.ceil(v/(1<<max(0,math.ceil(math.log2(v/leaf))))) for v in sizes]
    during_assembly = 16*width*(n+peak)+sum(q*v for q,v in zip(leaves,sizes))*item
    if axial_rows:
        depth = max(0,math.ceil(math.log2(peak/leaf)))
        height = math.ceil(axial_rows/(1<<depth))
        # Raw pivot rows and controls for a distant interval, two projected
        # copies of its largest sector and an allowance for the pilot.
        bound = min(352,int(.45*height))+24
        distant = (16*bound*(n+3*peak)+256.e6)
        adjacent = (2*height*peak*item+16*max(8_388_608,64*n)*2)
        during_assembly = max(during_assembly,distant,adjacent)
    during_solution = 16*2*chunk*(n+12*peak)
    # The panel buffers are released before factorization. With streamed
    # illumination, neither incident nor receive waves coexist with the
    # large range approximations. Charge persistent blocks in every phase.
    reserved = int(1.1*(resident+during_assembly))
    fact = int(1.1*(resident+(waves if chunk>=looks else 0)))
    solve = int(1.1*(resident+waves+during_solution))
    sizes_est = [v*v*item*min(1.,.70*(7500/v)**.55) for v in sizes]
    full = sum(v*v*item for v in sizes)
    if symmetric:
        if not axial_rows:
            raise ValueError("The symmetric layout requires aligned row groups")
        diagonal = [v*min(v,2*height)*item for v in sizes]
        sizes_est = [.5*(a+d) for a,d in zip(sizes_est,diagonal)]
        full = .5*(full+sum(diagonal))
    disk = 0
    storage = sum(sizes_est)
    if spill:
        disk = int(1.02*min(full,1.65*storage))+1048576
        storage = max(sizes_est)
    temp = item*max(2*min(peak,leaf)**2,3*max(leaves)*peak)
    # With a checked inverse the factorization cannot consume the accurate
    # operator in place. Allow an extra matrix in the largest sector, or
    # one additional strip transfer with spill. Charge the actual readers
    # and residual workspaces through Budget.need at run time.
    source = corrections = 0
    if factor_tolerance is not None:
        source = int(item*max(leaves)*math.ceil(peak/2) if spill else max(sizes_est))
        corrections = 64*peak*min(128,4*chunk)
    estimate = int(max(reserved+(0 if spill else storage),fact+storage+temp+source,
                       solve+storage+source+corrections))
    result = dict(reserve=reserved,allocate=limit-reserved,estimate=estimate,
                  factor_allocate=limit-fact,solve_allocate=limit-solve,
                  dtype=np.dtype(dtype).name,leaf=leaf,tolerance=tolerance,
                  disk=disk,chunk=chunk)
    if spill:
        # Estimate the largest *active* panels without charging every
        # finished descendant as resident. Three copies of the largest
        # strip can be live in reduce_piece. Parent coupling ranks and
        # dense fallback remain data dependent, under Budget.need.
        largest = max(leaves)
        result['minimum_with_disk'] = int(max(
            reserved+item*3*largest*math.ceil(peak/2),
            fact+temp+item*largest*largest+source,solve+item*largest*largest+source+corrections))
        result['estimate'] = max(estimate,result['minimum_with_disk'])
    if axial_rows:
        result.update(axial=True,depth=depth,symmetric=symmetric)
    if pack_scratch:
        result['pack_scratch'] = True
    if factor_tolerance is not None:
        result.update(factor_tolerance=factor_tolerance,retained_operator_work_bytes=source,
                      correction_work_bytes=corrections)
    return result


def plan_factor_disk(config,budget,probe_bytes):
    """If feasible, retain only what fits and reserve the rest on demand."""
    floor = config.get('minimum_with_disk')
    if floor is None:
        return False
    floor += probe_bytes
    config['minimum_with_disk'] = floor
    if floor<=budget<config['estimate']:
        config['in_memory_forecast'] = config['estimate']
        config['estimate'] = budget
        return True
    return False


def assemble_stream(operator,blocks,threads,cancel,stats,config,files=None):
    from .direct import support_points,row_plan,slab_rows
    from scipy.spatial import cKDTree
    raw,plans = row_plan(blocks)
    xyz = support_points(operator)[raw]
    spans = np.ptp(xyz,axis=0)
    if spans.max()>=2.*np.partition(spans,1)[1]:
        raw = raw[np.argsort(xyz[:,spans.argmax()],kind='stable')]
    else:
        raw = raw[cKDTree(xyz,leafsize=8).indices]
    pos = np.full(operator.size,-1,int)
    pos[raw] = np.arange(len(raw))
    cfg = Settings(np.dtype(config['dtype']),config['tolerance'],config['leaf'],96,
                   Budget(config['allocate']),cancel,Spool(files,config['disk']) if files else None,
                   pack_scratch=config.get('pack_scratch',False),
                   factor_tolerance=config.get('factor_tolerance'))
    out,permutations = [],[]
    for i,((row,which,sign),q) in enumerate(zip(plans,blocks)):
        check(cancel)
        order = np.argsort(pos[row],kind='stable')
        out.append(Hierarchy(order,cfg,seed=9271+i))
        lifts = [p[:,order].tocsr() for p in q.lifts]
        permutations.append((pos[row[order]],which[order],sign[order],lifts))
    size = slab_rows(operator.size)
    for lo in range(0,len(raw),size):
        check(cancel)
        selected = raw[lo:lo+size]
        start = perf_counter()
        matrix = operator.submatrix(selected,threads=threads,cancel=cancel)
        stats.record('assembly',start)
        for builder,(row,which,sign,lifts) in zip(out,permutations):
            start = perf_counter()
            first,end = np.searchsorted(row,[lo,lo+len(selected)])
            if first==end:
                continue
            reduced = np.empty((end-first,len(builder)),complex)
            for i,p in enumerate(lifts):
                dest = np.flatnonzero(which[first:end]==i)
                if len(dest):
                    scatter = np.zeros(len(selected),np.int32)
                    scatter[row[first+dest]-lo] = (dest+1)*sign[first+dest]
                    reduce_rows(matrix,p,threads,cancel,reduced,scatter)
            stats.record('reduction',start)
            start = perf_counter()
            builder.put(first,reduced)
            stats.record('compression',start)
            del reduced
        del matrix
        stats.notify('Assembled test rows',lo+len(selected),len(raw),
                     cfg.budget.bytes if cfg.spool is None else cfg.spool.end)
    stats.piece_bytes = cfg.budget.bytes if cfg.spool is None else cfg.spool.end
    stats.hierarchy = cfg.budget
    return out
