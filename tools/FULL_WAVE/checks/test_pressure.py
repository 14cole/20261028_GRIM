"""Disposable illumination must yield disk space to required matrix data."""
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase

import numpy as np

from fullwave.direct import Stats
from fullwave.disk import Files,Spool,WaveStore,FactorStore


class Pressure(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.files = Files(tmp.name)
        self.addCleanup(self.files.close)
        self.b = np.arange(800,dtype=complex).reshape(80,10)
        self.calls = []
        self.stats = Stats()

    def waves(self,sl):
        self.calls.append(sl.start)
        a = np.asfortranarray(self.b+sl.start)
        return a,a if sl.start!=1 else a.copy()+1j

    def test_factor_priority(self):
        # Three panels occupy four array allocations before the next sector.
        spool = Spool(self.files,4*self.b.nbytes)
        cache = WaveStore(spool,self.waves,self.stats)
        pairs = [cache(slice(i,i+1)) for i in range(3)]
        self.assertEqual(spool.room,0)
        hold = FactorStore(spool)
        # Store both completed factors in order to save one array of RAM.
        values = [SimpleNamespace(lu=self.b*factor) for factor in (3,4)]
        for a in values:
            hold.register(a)
        size = self.b.nbytes
        self.assertEqual(hold.fit(3*size,2*size),2*size)
        for factor,p in zip((3,4),values):
            np.testing.assert_array_equal(p.lu.read(),factor*self.b)
        self.assertLessEqual(spool.end,spool.limit)
        hold.release()
        for i in range(3):
            a,b = cache(slice(i,i+1))
            np.testing.assert_array_equal(a,pairs[i][0])
            np.testing.assert_array_equal(b,pairs[i][1])
            self.assertEqual(a is b,i!=1)
        report = self.stats.wave_cache
        self.assertGreaterEqual(report['evicted_bytes'],2*size)
        self.assertGreater(report['evictions'],0)
        self.assertEqual(report['evictions'],len(self.calls)-3)
        self.assertEqual(report['bytes'],4*size)
        self.assertEqual(spool.live,spool.limit)
        cache.release()
        self.assertEqual(spool.live,0)
        self.assertEqual(spool.holes,[(0,spool.end)])

    def test_stop_between_releases(self):
        size = self.b.nbytes
        spool = Spool(self.files,2*size)
        cache = WaveStore(spool,self.waves,self.stats)
        cache(slice(0,1))
        cache(slice(2,3))
        calls = iter([False,True])
        spool.cancel = lambda: next(calls)
        with self.assertRaises(InterruptedError):
            cache.make_room(2*size)
        self.assertEqual(spool.live,size)
        cache.release()
        self.assertEqual(spool.live,0)
        self.assertIsNone(spool.waves)

    def test_irreplaceable_blocks_and_failed_fit(self):
        size = self.b.nbytes
        spool = Spool(self.files,3*size)
        required = spool.put(np.vstack((self.b,self.b)))
        cache = WaveStore(spool,self.waves,self.stats)
        cache(slice(2,3))
        self.assertEqual(spool.room,0)
        # A single large factor cannot fit even without the cached panel.
        hold = FactorStore(spool)
        trial = SimpleNamespace(lu=np.vstack((self.b,self.b)))
        hold.register(trial)
        self.assertEqual(hold.fit(5*size,4*size),5*size)
        self.assertEqual(hold.size,0)
        np.testing.assert_array_equal(cache(slice(2,3))[0],self.b+2)
        self.assertEqual(len(self.calls),1)
        np.testing.assert_array_equal(required.read(),trial.lu)
        hold.release()
        cache.release()
        required.release()
        self.assertEqual(spool.live,0)
