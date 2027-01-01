"""Independent full matrix checks of a lower-accuracy factor reused for corrections."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from fullwave.hierarchy import Budget,Hierarchy,Piece,Settings
from fullwave.direct import Stats
from fullwave.disk import Files,Spool
from fullwave import correction as defect
from .defect_trial import active


def data(rng,shape,scale=1.):
    return scale*(rng.standard_normal(shape)+1j*rng.standard_normal(shape))


def matrix(cfg,width):
    """A chain of four blocks with arbitrary complex diagonal and mutual terms."""
    rng = np.random.default_rng(338)
    n = 4*width
    h = Hierarchy(rng.permutation(n),cfg,cuts=np.arange(5)*width)
    A = np.zeros((n,n),complex)
    for node in defect.nodes(h.root):
        a = slice(node.lo,node.hi)
        if node.children is None:
            d = data(rng,(node.n,node.n),.004)
            if cfg.symmetric:
                d += d.T
            d += np.eye(node.n)
            node.diag = cfg.store(np.asarray(d,dtype=cfg.dtype,order='F'),diagonal=True)
            A[a,a] = d
            continue
        top,bottom = slice(node.lo,node.mid),slice(node.mid,node.hi)
        for rows,cols,parts in ((top,bottom,node.upper),(bottom,top,node.lower)):
            if cfg.symmetric and parts is node.lower:
                A[bottom,top] = A[top,bottom].T
                continue
            for start in range(rows.start,rows.stop,width):
                r = slice(start,start+width)
                k = 10
                q = np.linalg.qr(data(rng,(width,k)))[0]
                v = data(rng,(k,cols.stop-cols.start),.03)
                v[-2:] *= .005
                parts.append(Piece(cfg.store(np.asarray(q,dtype=cfg.dtype,order='F')),
                                   cfg.store(np.asarray(v,dtype=cfg.dtype,order='C'))))
                A[r,cols] = q@v
    h.sketch = h.test@A
    return h,A,rng


@contextmanager
def problem(sym=True,scratch=False,packed=False):
    with TemporaryDirectory() as tmp:
        guard = Budget(100_000_000)
        files = Files(Path(tmp)) if scratch else None
        spool = Spool(files,80_000_000) if scratch else None
        cfg = Settings(np.dtype(np.complex64),1.e-5,80,32,guard,None,spool,
                       symmetric=sym,pack_scratch=packed)
        try:
            yield matrix(cfg,80)
        finally:
            if files is not None:
                files.close()
            assert not list(Path(tmp).iterdir())


class CheckInverse(unittest.TestCase):
    def test_all_rows(self):
        for sym in (True,False):
            for disk,pack in [(False,False),(True,False),(True,True)]:
                with self.subTest(symmetric=sym,disk=disk,packed=pack),problem(sym,disk,pack) as (h,A,rng):
                    log,stats = {},Stats()
                    b = data(rng,(len(A),11))
                    guard = h.cfg.budget
                    count = guard.bytes
                    with active(.03,log):
                        guard.enter('factorization',guard.limit)
                        f = h.factor(stats,None)
                        self.assertEqual(guard.bytes,count+f.bytes)
                        self.assertLess(f.log['retained_width'],f.log['original_width'])
                        guard.enter('substitution',guard.limit)
                        parts = []
                        for block in np.array_split(b,3,axis=1):
                            parts.append(h.solve(block,stats,None,f))
                        x = np.column_stack(parts)
                        reg = b[h.order]
                        check = A@x[h.order]
                        defect_ratio = np.linalg.norm(check-reg,axis=0)/np.linalg.norm(reg,axis=0)
                        self.assertLess(defect_ratio.max(),2.5e-6)
                        self.assertGreater(stats.corrections,0)
                        guard.finish_factor(f)
                    self.assertLess(log['final_maximum'],2.e-6)
                    self.assertGreater(log['initial_maximum'],log['final_maximum'])
                    self.assertEqual(log['columns'],11)
                    self.assertEqual(guard.bytes,0)
                    if disk:
                        self.assertEqual(h.cfg.spool.live,0)

    def test_failure(self):
        with problem() as (h,A,rng),active(.001):
            f = h.factor(Stats(),None)
            b = data(rng,(len(A),3))
            f.factor.solve = lambda rhs,cancel: np.zeros_like(rhs)
            with self.assertRaisesRegex(ValueError,'refinement.*failed'):
                f.solve(b)
            h.cfg.budget.finish_factor(f)

    def test_action_and_stop(self):
        with problem(False,True,True) as (h,A,rng):
            b = data(rng,(len(A),2))
            np.testing.assert_allclose(defect.action(h.root,b,h.cfg,None),A@b,rtol=1.e-5,atol=2.e-6)
            with self.assertRaises(InterruptedError):
                defect.action(h.root,b,h.cfg,lambda:True)
            with active(.001),self.assertRaises(InterruptedError):
                h.cfg.cancel = lambda:True
                h.factor(Stats(),h.cfg.cancel)

    def test_cap(self):
        with problem() as (h,A,rng),active(.002):
            f = h.factor(Stats(),None)
            guard = h.cfg.budget
            guard.enter('substitution',guard.bytes)
            with self.assertRaisesRegex(ValueError,'substitution'):
                f.solve(data(rng,(len(A),1)))
            guard.finish_factor(f)
            self.assertEqual(guard.bytes,0)
