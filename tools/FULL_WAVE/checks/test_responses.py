"""Substitution in reciprocal factors, including rank and memory fallbacks."""
from contextlib import closing
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

import numpy as np

from fullwave import Options
from fullwave.disk import Files,Spool
from fullwave.hierarchy import Budget,Piece
from fullwave.lowrank import Dense,SymmetricJoin,Responses


class ChildSolve(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(252)

    def data(self,m,n):
        return np.asfortranarray((self.rng.normal(size=(m,n))+
                                  1j*self.rng.normal(size=(m,n))).astype(np.complex64))

    def trial(self,n=320):
        def diagonal():
            a = self.data(n,n)
            a = (a+a.T)*np.float32(.006)
            a[np.diag_indices(n)] += 1+.2j
            return a
        a,d = diagonal(),diagonal()
        q,v = self.data(n,16)*np.float32(.015),self.data(16,n)*np.float32(.015)
        full = np.block([[a,q@v],[(q@v).T,d]])
        f = SymmetricJoin(Dense(a,None),Dense(d,None),Piece(q,v),None)
        return full,f

    @patch.object(Responses,'minimum',300)
    def test_both_directions(self):
        a,node = self.trial()
        n = node.left.n
        for left in [False,True]:
            control = self.data(n,140)
            distant = self.data(n,13)@self.data(13,140)
            b = np.vstack([distant,control] if left else [control,distant])
            orig = b.copy()
            guard = Budget(16_000_000)
            z = Responses(guard,500_000,2.e-6,None).inverse(node,b,left)
            self.assertGreater(guard.peak,500_000)
            self.assertEqual(guard.responses['attempts'],1)
            self.assertEqual(guard.responses['accepted'],1)
            self.assertLessEqual(guard.responses['maximum_error'],2.e-6)
            self.assertLess(guard.responses['solved_columns'],60)
            self.assertLess(np.linalg.norm(a@z-b)/np.linalg.norm(b),2.e-6)
            np.testing.assert_array_equal(orig,b)

    @patch.object(Responses,'minimum',300)
    def test_misses_and_cancel(self):
        a,node = self.trial()
        rhs = self.data(node.n,140)
        for cap in [1500,16_000_000]:
            guard = Budget(cap)
            helper = Responses(guard,1200,2.e-6,None)
            z = helper.inverse(node,rhs,False)
            self.assertEqual(guard.responses['accepted'],0)
            self.assertEqual(guard.responses['memory_skips'],int(cap==1500))
            self.assertEqual(guard.responses['attempts'],int(cap>1500))
            np.testing.assert_allclose(z,node.solve(rhs),atol=1.e-7)
            self.assertLess(np.linalg.norm(a@z-rhs)/np.linalg.norm(rhs),1.e-6)
        helper = Responses(guard,1200,2.e-6,lambda:True)
        with self.assertRaises(InterruptedError):
            helper.reduce(node.left,rhs[:node.left.n])

    @patch.object(Responses,'minimum',300)
    def test_spilled(self):
        a,node = self.trial()
        b = self.data(node.n,16)@self.data(16,160)
        guard = Budget(16_000_000)
        with TemporaryDirectory() as tmp,closing(Files(tmp)) as files:
            spool = Spool(files,16_000_000)
            guard.start_factor(spool)
            for f in [node.left,node.right,node]:
                guard.register(f)
            guard.add(node.bytes)
            guard.need(guard.limit-node.bytes+250_000)
            self.assertGreater(guard.store.savings,0)
            initial = guard.store.size
            helper = Responses(guard,400_000,2.e-6,None)
            y = helper.inverse(node,b,False)
            self.assertEqual(guard.store.size,initial)
            self.assertEqual(guard.responses['accepted'],1)
            self.assertLess(np.linalg.norm(a@y-b)/np.linalg.norm(b),2.e-6)
            guard.finish_factor(node)
            self.assertEqual(guard.bytes,0)
            self.assertEqual(spool.live,0)

    def test_options(self):
        Options(algorithm='symmetric',compress_joins=True).settings()
        for extra in [dict(precision='double'),dict(rank_tolerance=5.e-6),
                      dict(algorithm='axial'),dict(compress_joins='false')]:
            kw = dict(algorithm='symmetric',compress_joins=True)
            kw.update(extra)
            with self.assertRaisesRegex(ValueError,'compress_joins'):
                Options(**kw).settings()

    @patch.object(Responses,'minimum',300)
    def test_parent_residual(self):
        a,left = self.trial()
        d,right = self.trial()
        q = self.data(left.n,12)@self.data(12,140)*np.float32(.001)
        v = self.data(140,15)@self.data(15,right.n)*np.float32(.001)
        full = np.block([[a,q@v],[(q@v).T,d]])
        guard = Budget(24_000_000)
        helper = Responses(guard,2_000_000,2.e-6,None)
        root = SymmetricJoin(left,right,Piece(q,v),None,helper)
        self.assertEqual(guard.responses['accepted'],2)
        b = self.data(len(full),9)
        x = root.solve(b)
        self.assertEqual(guard.responses['attempts'],2)
        self.assertLess(np.linalg.norm(full@x-b)/np.linalg.norm(b),1.e-6)
