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


    def test_production_cache(self):
        for sym,packed in ((True,True),(False,False)):
            for cap in (0, 120000, 10000000):
                with self.subTest(sym=sym,packed=packed,cap=cap),problem(sym,True,packed) as (h,A,rng):
                    guard,stats = h.cfg.budget,Stats()
                    h.cfg.factor_tolerance = .002
                    f = h.factor(stats,None)
                    f.cache_bytes = cap
                    b = data(rng,(len(A),10))
                    initial = guard.bytes
                    guard.enter('substitution',guard.limit)
                    x = h.solve(b,stats,None,f)
                    read = h.cfg.spool.loaded
                    again = h.solve(b,stats,None,f)
                    np.testing.assert_array_equal(x,again)
                    np.testing.assert_allclose(A@x[h.order],b[h.order],atol=2.e-5,rtol=1.e-4)
                    if cap:
                        info, = f.log['operator_cache']
                        self.assertEqual(guard.bytes-initial,info['decoded_bytes'])
                        self.assertLessEqual(info['decoded_bytes'],cap)
                        self.assertGreater(info['decoded_bytes'],0)
                    if cap>1000000:
                        self.assertEqual(h.cfg.spool.loaded,read)
                        self.assertEqual(f.transfer,0)
                    else:
                        self.assertGreater(h.cfg.spool.loaded,read)
                    guard.finish_factor(f)
                    self.assertEqual(h.cfg.spool.live,0)
                    self.assertEqual(guard.bytes,0)

    def test_public_options(self):
        from fullwave import Options
        base = dict(factor_tolerance=.03,correction_cache_gb=.5,scratch_dir='.',algorithm='symmetric')
        Options(**base).settings()
        for changes in (dict(correction_cache_gb=0),dict(correction_cache_gb=np.nan),
                        dict(correction_cache_gb=True),dict(scratch_dir=None),
                        dict(factor_tolerance=None)):
            with self.subTest(opts=changes),self.assertRaisesRegex(ValueError,'correction_cache'):
                Options(**{**base,**changes}).settings()
