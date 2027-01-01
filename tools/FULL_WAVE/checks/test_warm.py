"""Substitution cache must retain the recorded operator and release every extent."""
import unittest
import numpy as np
from fullwave import correction
from fullwave.direct import Stats
from .test_defect import problem,data,active
from . import warm


class Reuse(unittest.TestCase):
    def test_round_trip(self):
        for symmetric in (True,False):
            for amount,stack in [(0,False),(210000,True),(10000000,True),(10000000,False)]:
                with self.subTest(sym=symmetric,cap=amount,stack=stack),problem(symmetric,True,True) as (h,A,rng):
                    b = data(rng,(len(A),7))
                    guard,stats = h.cfg.budget,Stats()
                    spool = h.cfg.spool
                    with active(.002):
                        guard.enter('factorization',guard.limit)
                        f = h.factor(stats,None)
                        guard.enter('substitution',guard.limit)
                        gold = correction.action(h.root,b,h.cfg,None)
                        before = guard.bytes
                        log = []
                        with warm.active(log,amount,stack):
                            x = h.solve(b,stats,None,f)
                            reads = spool.loaded
                            y = h.solve(b,stats,None,f)
                        self.assertEqual(len(log),1)
                        info = log[0]
                        self.assertLessEqual(info['decoded'],amount)
                        self.assertEqual(guard.bytes-before,info['decoded'])
                        if amount>=10000000:
                            self.assertEqual(reads,spool.loaded)
                            self.assertEqual(f.transfer,0)
                            self.assertEqual(spool.live,0)
                            self.assertEqual(info['groups']>0,stack)
                        else:
                            self.assertGreater(spool.loaded,reads)
                        np.testing.assert_allclose(warm.action(h.root,b,h.cfg,None),gold,rtol=1.e-5,atol=5.e-6)
                        np.testing.assert_allclose(x,y,atol=1.e-6)
                        np.testing.assert_allclose(A@x[h.order],b[h.order],rtol=1.e-4,atol=2.e-5)
                        guard.finish_factor(f)
                    self.assertEqual(spool.live,0)
                    self.assertEqual(guard.bytes,0)

    def test_room_and_cancel(self):
        for restricted in (True,False):
            with problem(True,True,True) as (h,A,rng),active(.002):
                guard = h.cfg.budget
                f = h.factor(Stats(),None)
                guard.enter('substitution',guard.bytes+f.transfer+64*len(h)*128+1024 if restricted else guard.limit)
                if restricted:
                    info = warm.reserve(f,10000000,True)
                    self.assertEqual(info['allowance'],1024)
                    self.assertLessEqual(info['decoded'],1024)
                else:
                    count = iter(range(1000))
                    with self.assertRaises(InterruptedError):
                        warm.reserve(f,10000000,True,lambda:next(count)>5)
                guard.finish_factor(f)
                self.assertEqual(guard.bytes,0)
                self.assertEqual(h.cfg.spool.live,0)
