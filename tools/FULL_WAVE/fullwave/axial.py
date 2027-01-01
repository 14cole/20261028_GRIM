"""Optional direct solver for elongated objects with separated axial strips.

All symmetry sectors use the same *physical* test leaf boundaries. A kernel
sample from one side of a leaf supplies a row interpolant for that side.
Only separated siblings can use it. Close, high-rank or poorly checked
blocks go through the original directly integrated route. The residual
sketch of each symmetry operator uses geometrically distributed, directly
integrated rows, never the interpolated rows.
"""
from __future__ import annotations
from dataclasses import dataclass
from time import perf_counter

import numpy as np
from scipy.linalg import interpolative,qr

from .assembly import reduce_rows
from . import orbits
from .direct import row_plan,support_points,slab_rows
from .disk import Spool
from .lowrank import block_norm
from .hierarchy import Hierarchy,Budget,Piece,Settings,reduce_piece,compact_piece,close_strips
from .blocked import product
from .topology import check


@dataclass
class Part:
    rows: np.ndarray
    which: np.ndarray
    sign: np.ndarray
    lifts: list
    order: np.ndarray
    cuts: np.ndarray
    matrix: Hierarchy | None = None


def _layout(operator,blocks,count,symmetric=False):
    """Verify a single axial coordinate and orbit owner per source."""
    raw,plans = row_plan(blocks)
    xyz = support_points(operator)
    spans = np.ptp(xyz,axis=0)
    elongated = spans.max()>=1.6*np.partition(spans,1)[1]
    if not elongated and not symmetric:
        return None
    x = xyz[:,spans.argmax()]*(operator.k0/(2*np.pi))
    if elongated:
        raw = raw[np.argsort(x[raw],kind='stable')]
    else:
        from scipy.spatial import cKDTree
        raw = raw[cKDTree(xyz[raw],leafsize=8).indices]
    pos = np.full(operator.size,-1,int)
    pos[raw] = np.arange(len(raw))
    cuts = np.arange(count+1)*len(raw)//count
    assigned = np.full(operator.size,-1,int)
    parts = []
    for (row,which,sign),q in zip(plans,blocks):
        order = np.argsort(pos[row],kind='stable')
        indices = pos[row[order]]
        local = np.searchsorted(indices,cuts)
        if np.min(np.diff(local))<1:
            return None
        lifts = []
        for p in q.lifts:
            p = p[:,order].tocsr()
            lengths = np.diff(p.indptr)
            if (lengths>1).any():
                return None
            active = np.flatnonzero(lengths)
            representative = indices[p.indices]
            previous = assigned[active]
            if ((previous!=-1)&(previous!=representative)).any():
                return None
            assigned[active] = representative
            lifts.append(p)
        parts.append(Part(indices,which[order],sign[order],lifts,order,local))
    if (assigned<0).any():
        return None
    if not elongated or np.max(abs(x[raw[assigned]]-x))>max(np.ptp(x),1.)*1.e-9:
        if not symmetric:
            return None
        # A good spatial tree still gives symmetric compression. Disable
        # directional interpolation when isometries change the long axis.
        x = np.zeros_like(x)
    sources = np.argsort(assigned,kind='stable')
    ends = np.searchsorted(assigned[sources],cuts)
    return raw,cuts,parts,x,sources,ends


def _slots(node,i,n):
    """Return leaf-index intervals for the diagonal and all siblings."""
    start = 0
    result = {}
    while n>1:
        n //= 2
        if i<start+n:
            result[start+n,start+2*n] = node.upper
            node = node.children[0]
        else:
            result[start,start+n] = node.lower
            node = node.children[1]
            start += n
    result[i,i+1] = node
    return result


def _relative(diff,actual,axis):
    norm = np.linalg.norm(actual,axis=axis)
    err = np.linalg.norm(diff,axis=axis)
    floor = max(1.e-100,float(norm.max())*1.e-4)
    return float(np.linalg.norm(err)/max(np.linalg.norm(norm),1.e-100)),float(
        np.max(err/np.maximum(norm,floor)))


class Interactions:
    def __init__(self,op,rows,samples,threads,cfg,stats,info,rng):
        self.op,self.rows,self.samples = op,rows,samples
        self.pairs = None
        self.threads,self.cfg,self.stats,self.info,self.rng = threads,cfg,stats,info,rng
        self.split = None

    def integrate(self,rows,columns):
        start = perf_counter()
        z = self.op.submatrix(rows,columns,threads=self.threads,cancel=self.cfg.cancel)
        self.stats.record('assembly',start)
        self.info['integrated_entries'] += z.size
        return z

    def pilot(self,cols,from_left):
        """Select skeleton rows using only training columns. Keep independent columns."""
        m,n = len(self.rows),len(cols)
        # A random part over the full extent, a second part adjacent to
        # the test leaf. Retain further random columns for validation.
        limit = min(352,int(.45*m))
        nt = min(576,max(144,2*limit))
        nv = max(48,nt//5)
        if n<4*(nt+nv) or m<144:
            return None
        self.info['trials'] += 1
        sample = self.rng.choice(n,nt+nv,replace=False)
        closer = self.rng.choice(max(n//8,nt),nt//2,replace=False)
        indices = np.r_[closer if from_left else n-1-closer,sample]
        take = indices[np.sort(np.unique(indices,return_index=True)[1])[:nt+nv]]
        self.rng.shuffle(take)
        y = self.integrate(self.rows,cols[take])
        start = perf_counter()
        try:
            check(self.cfg.cancel)
            power = np.linalg.norm(y[:,:nt],axis=0)
            if not power.max()>1.e-100:
                return None
            a = y[:,:nt].T/np.maximum(power,power.max()*1.e-4)[:,None]
            # Use the deterministic ID. No global randomness or unvalidated
            # low-rank truncation in the choice of source or test rows.
            tol = self.cfg.tolerance
            rank,idx,p = interpolative.interp_decomp(a,tol*.012,rand=False)
            if not 0<rank<=limit or not np.isfinite(p).all() or abs(p).max()>12.:
                return None
            coeff = np.empty((m,rank),complex)
            coeff[idx[:rank]] = np.eye(rank)
            coeff[idx[rank:]] = p.T
            selected = idx[:rank]
            validation = y[:,nt:]
            diff = validation-product(coeff,validation[selected],self.cfg.cancel)
            avg,col = _relative(diff,validation,0)
            if not (avg<.4*tol and col<2.*tol):
                return None
            return coeff,selected,col
        finally:
            self.stats.record('interpolation',start)

    def distant(self,cols,from_left):
        pilot = self.pilot(cols,from_left)
        if pilot is None:
            return None
        coeff,selected,col = pilot
        rank = len(selected)
        # These controls are chosen before the pilot. They contribute
        # exactly to the residual sketch regardless of ID acceptance.
        take = np.r_[selected,self.samples]
        raw = self.integrate(self.rows[take],cols)
        start = perf_counter()
        try:
            error = np.zeros(len(self.samples))
            norm = np.zeros_like(error)
            for j in range(0,len(cols),8192):
                check(self.cfg.cancel)
                sl = slice(j,j+8192)
                target = raw[rank:,sl]
                d = product(coeff[self.samples],raw[:rank,sl],self.cfg.cancel)-target
                error += np.sum(abs(d)**2,axis=1)
                norm += np.sum(abs(target)**2,axis=1)
            avg = np.sqrt(error.sum()/max(norm.sum(),1.e-100))
            worst = np.sqrt(np.max(error/np.maximum(norm,max(norm.max()*1.e-8,1.e-100))))
            tol = self.cfg.tolerance
            if not (avg<.45*tol and worst<1.5*tol):
                return None
            a = self.info
            a['accepted'] += 1
            a['interpolated_entries'] += (len(self.rows)-rank)*len(cols)
            a['maximum_rank'] = max(a['maximum_rank'],rank)
            a['maximum_column_check'] = max(a['maximum_column_check'],col)
            a['maximum_row_check'] = max(a['maximum_row_check'],float(worst))
            return coeff,raw
        finally:
            self.stats.record('interpolation',start)


class Target:
    """One symmetry sector for one physical row strip."""
    def __init__(self,part,i,count,cuts,samples,stats,threads):
        self.h = part.matrix
        self.cfg = self.h.cfg
        self.slots = _slots(self.h.root,i,count)
        first,end = part.cuts[i:i+2]
        self.m = end-first
        self.cols = part.cuts
        self.sketch = self.h.test[:,first:end]
        self.stats,self.threads = stats,threads
        probe = np.full(cuts[i+1]-cuts[i],-1)
        probe[samples] = np.arange(len(samples))
        self.transforms = []
        for j,lift in enumerate(part.lifts):
            dest = np.flatnonzero(part.which[first:end]==j)
            rows = part.rows[first+dest]-cuts[i]
            values = part.sign[first+dest].copy()
            if self.cfg.symmetric:
                values *= self.h.weight[first+dest]
            self.transforms.append((dest,rows,values,probe[rows],lift))

    def observe(self,physical):
        """Project complete physical rows even for the omitted lower triangle."""
        for dest,rows,sign,probe,lift in self.transforms:
            hit = np.flatnonzero(probe>=0)
            if len(hit):
                reduced = reduce_rows(physical,lift,self.threads,self.cfg.cancel)
                self.h.sketch += self.sketch[:,dest[hit]]@(sign[hit,None]*reduced[probe[hit]])

    def direct(self,cols,a,b):
        lo,hi = self.cols[[a,b]]
        self.data = np.empty((self.m,hi-lo),self.cfg.dtype)
        self.projections = [p[cols,lo:hi].tocsr() for *_,p in self.transforms]
        self.selection = slice(lo,hi)

    def consume(self,raw,start):
        n = len(raw)
        for (dest,rows,sign,_,_),p in zip(self.transforms,self.projections):
            take = np.flatnonzero((rows>=start)&(rows<start+n))
            if not len(take):
                continue
            scatter = np.zeros(n,np.int32)
            scatter[rows[take]-start] = (np.arange(len(take))+1)*np.sign(sign[take])
            local = np.empty((len(take),p.shape[1]),complex)
            reduce_rows(raw,p,self.threads,self.cfg.cancel,local,scatter)
            if self.cfg.symmetric:
                local *= abs(sign[take,None])
            else:
                self.h.sketch[:,self.selection] += self.sketch[:,dest[take]]@local
            self.data[dest[take]] = local

    def expand(self,whole,near,far,cols,coeff,raw):
        """Append a lifted far part to the directly integrated near part.

        The complete strip goes through the ordinary compression path.
        Only the residual projection sees raw controls beyond the pivots.
        """
        cfg = self.cfg
        start,stop = self.cols[list(whole)]
        new = np.empty((self.m,stop-start),cfg.dtype)
        a,b = self.cols[list(near)]
        new[:,a-start:b-start] = self.data
        self.data = new
        a,b = self.cols[list(far)]
        rank = coeff.shape[1]
        for dest,rows,sign,probe,lift in self.transforms:
            if not len(dest):
                continue
            projection = lift[cols,a:b].tocsr()
            right = reduce_rows(raw,projection,self.threads,cfg.cancel)
            hit = np.flatnonzero(probe>=0)
            if len(hit) and not cfg.symmetric:
                self.h.sketch[:,a:b] += self.sketch[:,dest[hit]]@(
                    sign[hit,None]*right[rank+probe[hit]])
            left = sign[:,None]*coeff[rows]
            for j in range(0,b-a,2048):
                check(cfg.cancel)
                count = min(b-a-j,2048)
                x = product(left,right[:rank,j:j+count],cfg.cancel)
                new[dest,a-start+j:a-start+j+count] = x
                del x
            del left,right,projection

    def finish(self,key):
        slot = self.slots[key]
        if isinstance(slot,list):
            slot.append(reduce_piece(self.data,self.cfg))
        else:
            if self.cfg.symmetric:
                # Diagonal blocks should already agree up to roundoff.
                defect = block_norm(self.data-self.data.T)/max(1.e-100,block_norm(self.data))
                if defect>1.e-6:
                    raise ValueError(f"Reciprocal diagonal failed its symmetry check ({defect:.3g})")
                self.data = .5*(self.data+self.data.T)
            slot.diag = self.cfg.store(np.asfortranarray(self.data),diagonal=True)
        del self.data,self.projections

    def close(self,i,quarters,record):
        # A sibling of width w receives exactly w consecutive leaves.
        # Compute boundaries from the leaf number, since each successful
        # partial merge shortens the list of pieces.
        for (a,b),parts in self.slots.items():
            width = b-a
            if width<4 or not parts:
                continue
            start = b if b<=i else a-width
            done = i-start+1
            if quarters and width>=8 and done%(width//4)==0:
                close_strips(parts,width//4,self.cfg,record,partial=True)
            if done==width:
                close_strips(parts,len(parts),self.cfg,record)

    def distant(self,groups,cols,coeff,raw,*,compact=True):
        """Fold the short matrix first. Hand orthonormal strips to HODLR."""
        lo,hi = self.cols[[groups[0][0],groups[-1][1]]]
        cfg = self.cfg
        start = perf_counter()
        rank = coeff.shape[1]
        width = sum(min(len(d),rank) for d,*_ in self.transforms)
        q = np.zeros((self.m,width),cfg.dtype,order='F')
        v = np.empty((width,hi-lo),cfg.dtype)
        k = 0
        for dest,rows,sign,probe,lift in self.transforms:
            if not len(dest):
                continue
            p = lift[cols,lo:hi].tocsr()
            right = reduce_rows(raw,p,self.threads,cfg.cancel)
            hit = np.flatnonzero(probe>=0)
            if len(hit) and not cfg.symmetric:
                self.h.sketch[:,lo:hi] += self.sketch[:,dest[hit]]@(
                    sign[hit,None]*right[rank+probe[hit]])
            # Orthonormality matters for the subsequent stack compression.
            # Different lifts have disjoint row supports in this sector.
            u,r = qr(sign[:,None]*coeff[rows],mode='economic',check_finite=False,overwrite_a=True)
            out = slice(k,k+len(r))
            q[dest,out] = u
            for j in range(0,hi-lo,8192):
                check(cfg.cancel)
                sl = slice(j,j+8192)
                v[out,sl] = product(r,right[:rank,sl],cfg.cancel)
            del right
            k += len(r)
        self.stats.record('reduction',start)
        start = perf_counter()
        for a,b in groups:
            check(cfg.cancel)
            data = v[:,self.cols[a]-lo:self.cols[b]-lo]
            if compact:
                projected = compact_piece(q,data,cfg,self.stats.axial)
                if projected is not None:
                    self.slots[a,b].append(projected)
                    continue
            if q.size+data.size < .80*self.m*data.shape[1]:
                strip = Piece(cfg.store(q.copy(order='F')),cfg.store(data.copy()))
                cfg.budget.record(len(data),0.)
            else:
                strip = reduce_piece(product(q,data,cfg.cancel),cfg)
            self.slots[a,b].append(strip)
        self.stats.record('compression',start)


def _reduce_exact(interactions,targets,cols,a,b):
    if (interactions.cfg.dtype==np.complex64 and interactions.op.size>=8192
            and len(interactions.rows)*len(cols)>=512*512):
        return orbits.reduce(interactions,targets,cols,a,b,tile=0)
    _reduce_separate(interactions,targets,cols,a,b)


def _reduce_separate(interactions,targets,cols,a,b):
    start = perf_counter()
    for target in targets:
        target.direct(cols,a,b)
    interactions.stats.record('reduction',start)
    height = slab_rows(len(cols))
    for startrow in range(0,len(interactions.rows),height):
        physical = interactions.rows[startrow:startrow+height]
        raw = interactions.integrate(physical,cols)
        tick = perf_counter()
        for target in targets:
            target.consume(raw,startrow)
        interactions.stats.record('reduction',tick)
        del raw


def _partial(it,targets,cols,a,b,i,ends,quarters,positions=None):
    """Keep a contiguous far piece while evaluating the near end exactly.

    Charge additional buffers to the adaptive budget. No blocks have
    been allocated when a candidate is declined. Never interpolate
    across a close interaction when using this in the physical solver.
    """
    if b-a<4 or a<=i<b:
        return False
    above = a>i
    record = it.info.setdefault('split',dict(attempts=0,accepted=0,
        memory_skips=0,rank=0,distant_columns=0,quarters=[0,0,0]))
    maximum = min(352,int(.45*len(it.rows)))
    bound = maximum+len(it.samples)
    record['attempts'] += 1
    for q in quarters:
        check(it.cfg.cancel)
        n = q*(b-a)//4
        near = (a,a+n) if above else (b-n,b)
        far = (a+n,b) if above else (a,b-n)
        if positions is not None:
            first,last = positions
            gap = first[far[0]]-last[i] if above else first[i]-last[far[1]-1]
            if gap<2.5:
                continue

        def subset(pair):
            u,v = ends[list(pair)]-ends[a]
            return cols[u:v]

        farcols = subset(far)
        # The ordinary direct reserve covers full strips for all
        # targets and the integration slabs. Count pivot and control
        # rows, the largest converted strip's near end and far
        # projection, a copy of the left factor and an expansion panel.
        extra = max(
            int(z.m*(z.cols[near[1]]-z.cols[near[0]])*it.cfg.itemsize)+
            16*int((bound+z.sketch.shape[0]+2*len(it.samples))*(z.cols[far[1]]-z.cols[far[0]])+
                   z.m*(2048+2*maximum))
            for z in targets)
        extra += 16*(bound*len(farcols)+len(it.rows)*maximum)
        if extra>it.cfg.budget.room:
            record['memory_skips'] += 1
            continue
        it.cfg.budget.need(extra)
        accepted = it.distant(farcols,above)
        if accepted is not None:
            break
    else:
        return False
    coeff,raw = accepted
    record['accepted'] += 1
    record['quarters'][q-1] += 1
    record['rank'] = max(record['rank'],coeff.shape[1])
    record['distant_columns'] += len(farcols)
    _reduce_exact(it,targets,subset(near),*near)
    start = perf_counter()
    for target in targets:
        check(it.cfg.cancel)
        target.expand((a,b),near,far,farcols,coeff,raw)
    it.stats.record('expand',start)
    return True


def _direct(interactions,targets,cols,a,b):
    split = interactions.split
    if (split is None or b-a<4 or len(cols)<split[0] or
            not _partial(interactions,targets,cols,a,b,*split[1:])):
        _reduce_exact(interactions,targets,cols,a,b)
    _finish(interactions,targets,a,b)


def _finish(interactions,targets,a,b):
    start = perf_counter()
    for target in targets:
        check(interactions.cfg.cancel)
        target.finish((a,b))
    interactions.stats.record('compression',start)


def _from_side(interactions,targets,groups,sources,ends,from_left):
    """Peel off the closest sibling when the interpolation check fails."""
    while groups:
        check(interactions.cfg.cancel)
        a,b = groups[0][0],groups[-1][1]
        cols = sources[ends[a]:ends[b]]
        accepted = interactions.distant(cols,from_left)
        if accepted is not None:
            coeff,raw = accepted
            for target in targets:
                target.distant(groups,cols,coeff,raw)
            return
        a,b = groups.pop(0 if from_left else -1)
        _direct(interactions,targets,sources[ends[a]:ends[b]],a,b)


def assemble_stream(operator,blocks,threads,cancel,stats,config,files=None):
    count = 1<<config['depth']
    symmetric = config.get('symmetric',False)
    layout = _layout(operator,blocks,count,symmetric) if count>=4 or symmetric else None
    if layout is None:
        if symmetric:
            raise ValueError("Cannot align reciprocal blocks. Use the hierarchical algorithm")
        from .hierarchy import assemble_stream as ordinary
        stats.axial = dict(enabled=False,reason="Too few strips or incompatible axial symmetry. "
                                               "Using directly integrated hierarchy")
        return ordinary(operator,blocks,threads,cancel,stats,config,files)
    raw,cuts,parts,x,sources,ends = layout
    cfg = Settings(np.dtype(config['dtype']),config['tolerance'],config['leaf'],96,
                   Budget(config['allocate']),cancel,Spool(files,config['disk']) if files else None,
                   symmetric,config.get('ram_retention_limit',0),
                   pack_scratch=config.get('pack_scratch',False),
                   regional=len(getattr(operator,'ops',()))>1,
                   compress_joins=config.get('compress_joins',False),
                   factor_tolerance=config.get('factor_tolerance'))
    # Stratified exact verification, independent of interpolation and HODLR.
    rng = np.random.default_rng(739)
    witness = np.zeros(len(raw),bool)
    for a,b in zip(cuts,cuts[1:]):
        witness[a+rng.choice(b-a,min(24,b-a),replace=False)] = True
    for j,part in enumerate(parts):
        part.matrix = Hierarchy(part.order,cfg,seed=1453+j,cuts=part.cuts,witness=witness[part.rows])
        if symmetric:
            # If Z P = P A, then P.T Z P = (P.T P) A = D A. D is the
            # diagonal orbit multiplicity. Weight the right sides as well.
            part.matrix.weight = blocks[j].multiplicity[part.order].astype(float)
    info = stats.axial = dict(enabled=True,trials=0,accepted=0,maximum_rank=0,maximum_column_check=0.,
                             compacted=0,compact_input_bytes=0,compact_output_bytes=0,compact_remainder=0.,
                             maximum_row_check=0.,interpolated_entries=0,integrated_entries=0,
                             full_entries=len(raw)*operator.size,control_rows=int(witness.sum()),strips=count)
    pair_map = orbits.pairs(operator) if symmetric and operator.size>=8192 else None
    pos = x[raw]
    intervals = pos[cuts[:-1]],pos[cuts[1:]-1]
    minimum = config.get('split_minimum',32000)
    early = cfg.spool is not None and count>=8 and not config.get('defer_merges')
    if early:
        info['early_merge'] = dict(attempts=0,completed=0,partial=0,input_bytes=0,output_bytes=0)
    rng = np.random.default_rng(983)
    for i,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
        check(cancel)
        samples = np.flatnonzero(witness[lo:hi])
        interactions = Interactions(operator,raw[lo:hi],samples,threads,cfg,stats,info,rng)
        interactions.pairs = pair_map
        if minimum and pos[-1]-pos[0]>=2.5:
            interactions.split = (minimum,i,ends,(1,2,3),intervals)
        targets = [Target(p,i,count,cuts,samples,stats,threads) for p in parts]
        if symmetric:
            physical = interactions.integrate(raw[lo+samples],None)
            start = perf_counter()
            for target in targets:
                target.observe(physical)
            stats.record('verification_rows',start)
            del physical
        left,right = [],[]
        # All intervals are complete sibling subtrees. They are disjoint
        # and together with the diagonal cover every source column once.
        for a,b in sorted(targets[0].slots):
            if symmetric and b<=i:
                continue
            if pos[lo]-pos[cuts[b]-1]>=2.5:
                left.append((a,b))
            elif pos[cuts[a]]-pos[hi-1]>=2.5:
                right.append((a,b))
            else:
                _direct(interactions,targets,sources[ends[a]:ends[b]],a,b)
        _from_side(interactions,targets,left,sources,ends,False)
        _from_side(interactions,targets,right,sources,ends,True)
        if early:
            start = perf_counter()
            for target in targets:
                check(cancel)
                target.close(i,'forecast_disk' in config,info['early_merge'])
            stats.record('early_merge',start)
        stats.notify('Assembled axial strips',i+1,count,
                     cfg.budget.bytes if cfg.spool is None else cfg.spool.end)
    stats.piece_bytes = cfg.budget.bytes if cfg.spool is None else cfg.spool.end
    if cfg.retained_bytes:
        info['resident_matrix_bytes'] = cfg.budget.bytes
        stats.piece_bytes += cfg.budget.bytes
    stats.hierarchy = cfg.budget
    return [part.matrix for part in parts]
