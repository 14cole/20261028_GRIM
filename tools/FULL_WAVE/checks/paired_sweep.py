"""Use the tested symmetry relations through full factors on an impedance mesh."""
from contextlib import contextmanager
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import axial
from fullwave.hierarchy import Piece
from fullwave.topology import check
from .sector_parity import aligned,match,opposite,repeated


POLICIES = ['ordered','mates','self','paired','energy']


def reorder(piece,locked):
    """Keep exceptional rows first. Present the rest by decreasing coefficient energy.

    A prefix might subsequently be used for an inexact inverse. This
    permutation alone cannot change the represented product in exact arithmetic.
    """
    q,v = piece.q,piece.v
    assert 0<=locked<=len(v)
    tail = v[locked:]
    power = np.einsum('ij,ij->i',tail.real,tail.real,dtype=float)
    power += np.einsum('ij,ij->i',tail.imag,tail.imag,dtype=float)
    order = np.r_[np.arange(locked),locked+np.argsort(-power,kind='stable')]
    return Piece(np.asfortranarray(q[:,order]),np.ascontiguousarray(v[order]))


class Paired:
    def __init__(self,variant):
        if variant not in POLICIES:
            raise ValueError('Choose a paired compression scheme')
        self.variant = variant
        self.base = axial._layout
        self.fallback = axial._finish
        self.log = dict(attempts=0,accepted=0,bound=0.,locked=0,width=0,
                        shared_bytes=0,held=0,seconds=0.,aligned_s=0.)

    def layout(self,op,blocks,count,symmetric):
        tick = perf_counter()
        if not symmetric:
            raise ValueError('This trial needs a reciprocal matrix')
        answer = aligned(op,blocks,count,symmetric,layout=self.base)
        raw,cuts,self.parts = answer[:3]
        self.indices = {int(r):j for j,r in enumerate(raw[cuts[:-1]])}
        combined = match(self.parts)
        assert sorted({q for a in combined for q in (a.left,a.right)})==list(range(len(blocks)))
        self.pairs = [p for p in combined if (self.variant in ('paired','energy')
            or self.variant=='mates' and p.left!=p.right or self.variant=='self' and p.left==p.right)]
        self.log['pairs'] = len(self.pairs)
        self.log['aligned_s'] += perf_counter()-tick
        return answer

    def finish(self,it,targets,a,b):
        i = self.indices[int(it.rows[0])]
        if not self.pairs or a==i:
            return self.fallback(it,targets,a,b)
        start = perf_counter()
        cfg = it.cfg
        info = self.log
        done = set()
        for pair in self.pairs:
            check(cfg.cancel)
            ids = (pair.left,) if pair.left==pair.right else (pair.left,pair.right)
            data = [targets[j].data for j in ids]
            m,n = data[0].shape
            limit = int(.78*m*n/(m+n))
            extra = 8*data[0].nbytes+256*(m+n)
            if limit<64 or extra>cfg.budget.room:
                info['held'] += 1
                continue
            cfg.budget.need(extra)
            rows = pair.interval(self.parts,i,i+1)
            cols = pair.interval(self.parts,a,b)
            algo = repeated if len(ids)==1 else opposite
            tic = perf_counter()
            info['attempts'] += 1
            detail = {}
            pieces = algo(*data,rows,cols,cfg.tolerance*.45,limit,cfg.batch,cfg.cancel,detail)
            del data
            if pieces is not None:
                info['accepted'] += 1
                info['bound'] = max(info['bound'],detail['bound'])
                for j,part in zip(ids,pieces,strict=True):
                    locked = detail['retained']
                    if self.variant=='energy':
                        part = reorder(part,locked)
                    info['shared_bytes'] += part.bytes
                    info['locked'] += locked
                    info['width'] += len(part.v)
                    cfg.budget.record(len(part.v),detail['bound'])
                    item = Piece(cfg.store(part.q),cfg.store(part.v))
                    targets[j].slots[a,b].append(item)
                    del targets[j].data,targets[j].projections
                    done.add(j)
                del part,pieces
            info['seconds'] += perf_counter()-tic
        for j,obj in enumerate(targets):
            if j not in done:
                check(cfg.cancel)
                obj.finish((a,b))
        it.stats.record('compression',start)


@contextmanager
def activate(variant):
    pair = Paired(variant)
    with patch.object(axial,'_layout',pair.layout),patch.object(axial,'_finish',pair.finish):
        yield pair.log


def smoke():
    """A small full-system check, independent of the 4 GHz comparison."""
    import json
    from fullwave import solve
    from orchestration.checks.full_wave.bodies import turned
    from .combined import active, model, orbit, pair_kernel
    lib = orbit.build()
    batch = pair_kernel.build()
    batch.fw_experiment(pair_kernel.NAMES.index('joint'))
    opt = dict(quality='survey',threads=1,algorithm='symmetric',leaf_size=412,
               minimum=2180,precision='mixed',rank_tolerance=3.e-5,factor_tolerance=.03)
    t = turned([(0.,.43),(.024,.42),(.024,-.42),(0.,-.43)],12)
    for variant in ['ordered','energy']:
        with active('skin',variant,'joint',lib,batch,0) as info:
            r = solve(t,[.85],np.arange(11.),[0.],options=opt,progress=None,**model('loaded'))
        d = r.diagnostics[0]
        if variant=='ordered':
            old = r.field
        change = float(abs(r.field-old).max()/abs(old).max())
        print(json.dumps(dict(variant=variant,dof=d['dof'],sectors=d['sectors'],
                              parity=info['parity'],change=change)),flush=True)
        if variant=='energy':
            assert info['parity']['accepted']>0 and change<1.e-4


if __name__=='__main__':
    smoke()
