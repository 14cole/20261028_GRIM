from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from fullwave.disk import Files, Matrix
from fullwave.direct import Stats, factor_and_solve
from fullwave import solve
from orchestration.checks.full_wave.bodies import box


class OutOfCore(unittest.TestCase):
    def test_scattered_space(self):
        from fullwave.disk import Spool
        rng = np.random.default_rng(913)
        with TemporaryDirectory() as folder:
            files = Files(folder)
            try:
                a = rng.normal(size=(9,7,5))+1j*rng.normal(size=(9,7,5))
                spool = Spool(files,a.nbytes)
                refs = [spool.put(x) for x in a]
                for p in refs[1::2]:
                    p.release()
                with self.assertRaisesRegex(ValueError,'released'):
                    refs[1].read()
                with self.assertRaisesRegex(ValueError,'released twice'):
                    refs[1].release()
                # This F-ordered matrix cannot fit in a contiguous hole.
                b = np.asfortranarray(a[1::2].reshape(14,10))
                new = spool.put(b)
                self.assertEqual(len(new.spans),4)
                self.assertEqual(spool.room,0)
                self.assertEqual(spool.end,a.nbytes)
                self.assertEqual(spool.reused,b.nbytes)
                self.assertTrue(new.read().flags.f_contiguous)
                np.testing.assert_array_equal(new.read(),b)
                for count in range(b.shape[1]+1):
                    loaded = spool.loaded
                    np.testing.assert_array_equal(new.read(count),b[:,:count])
                    self.assertEqual(spool.loaded-loaded,b[:,:count].nbytes)
                with self.assertRaisesRegex(ValueError,'planned disk'):
                    spool.put(np.ones((1,1)))
                for i in range(0,len(refs),2):
                    np.testing.assert_array_equal(refs[i].read(),a[i])
                    refs[i].release()
                new.release()
                self.assertEqual(spool.holes,[(0,a.nbytes)])
                self.assertEqual(spool.live,0)
                whole = a.reshape(21,15)
                np.testing.assert_array_equal(spool.put(whole).read(),whole)
            finally:
                files.close()

    def test_variable_allocations(self):
        from fullwave.disk import Spool
        rng = np.random.default_rng(582)
        with TemporaryDirectory() as folder:
            files = Files(folder)
            try:
                pool = Spool(files,30000)
                records = []
                for i in range(500):
                    n = int(rng.integers(1,100))
                    if n*32<=pool.room and (not records or rng.random()<.63):
                        a = rng.normal(size=(n,4))
                        if i%2:
                            a = a.T
                        records.append((pool.put(a),a))
                    else:
                        p,data = records.pop(rng.integers(len(records)))
                        np.testing.assert_array_equal(p.read(),data)
                        p.release()
                    self.assertEqual(pool.live,sum(v.nbytes for _,v in records))
                    self.assertEqual(pool.live+sum(b-a for a,b in pool.holes),pool.end)
                    self.assertLessEqual(pool.end,pool.limit)
                for p,data in records:
                    np.testing.assert_array_equal(p.read(),data)
                    p.release()
                self.assertEqual(pool.live,0)
            finally:
                files.close()

    def test_wave_store(self):
        from fullwave.disk import Spool,WaveStore
        with TemporaryDirectory() as folder:
            files = Files(folder)
            try:
                b = np.arange(120,dtype=complex).reshape(6,20,order='F')
                w = np.arange(120,dtype=complex).reshape(6,20)
                def waves(sl):
                    return b,b if sl.start==0 else w
                stats = Stats()
                store = WaveStore(Spool(files,3*b.nbytes),waves,stats)
                for _ in range(2):
                    for i in range(3):
                        tx,rx = store(slice(i,i+1))
                        np.testing.assert_array_equal(tx,b)
                        np.testing.assert_array_equal(rx,w if i else b)
                        self.assertEqual(tx is rx,i==0)
                self.assertEqual(stats.wave_cache,dict(bytes=3*b.nbytes,hits=2,computed=4))
            finally:
                files.close()

    def test_reuse_waves(self):
        with TemporaryDirectory() as folder:
            kw = dict(mesh=box([-.045]*3,[.045]*3),frequencies=[.75],
                      azimuths=np.linspace(1.,44.,103),elevations=[18.],progress=None)
            # Keep more independent directions than the disk batch
            # length so this test exercises cache eviction and reuse.
            base = dict(minimum=160,algorithm='hierarchical',scratch_dir=folder,threads=1,
                        angular_interpolation=False)
            old = solve(**kw,options=dict(base,cache_waves=False))
            new = solve(**kw,options=dict(base,cache_waves=True))
            np.testing.assert_allclose(old.field,new.field,atol=2.e-13)
            info = new.diagnostics[0]['hierarchy']
            self.assertGreater(info['wave_cache']['hits'],0)
            self.assertEqual(info['wave_cache']['bytes'],info['wave_allowance'])
            self.assertLessEqual(info['piece_bytes']+info['wave_cache']['bytes'],info['disk'])
            self.assertEqual(info['scratch_io']['live_bytes'],0)
            self.assertGreater(info['scratch_io']['reused_bytes'],0)
            self.assertLessEqual(info['scratch_io']['peak_bytes'],info['disk'])
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_pivoting(self):
        for n in [2,30,115,196]:
            rng = np.random.default_rng(55434)
            a = rng.normal(size=(n,n))+1j*rng.normal(size=(n,n))
            b = rng.normal(size=(n,9))+1j*rng.normal(size=(n,9))
            perm = rng.permutation(n)
            with TemporaryDirectory() as tmp:
                files = Files(tmp)
                try:
                    z = Matrix(n,files)
                    for group in np.array_split(perm,2):
                        z.put(group,a[group])
                    for mode in ('double','mixed'):
                        x = factor_and_solve(z,b,Stats(),precision=mode,panel=22)
                        self.assertLess(np.linalg.norm(a@x-b)/np.linalg.norm(b),1.e-9)
                finally:
                    files.close()
                self.assertFalse(list(Path(tmp).iterdir()))

    def test_cleanup(self):
        body = box([-.1]*3,[.1]*3)
        with TemporaryDirectory() as tmp:
            kw = dict(mesh=body,frequencies=[.8],azimuths=[1.,48.],progress=None)
            opts = dict(minimum=130,precision='mixed')
            for split in (True,False):
                opt = dict(opts,symmetry=split)
                memory = solve(**kw,options=opt)
                disk = solve(**kw,options=dict(opt,scratch_dir=tmp))
                np.testing.assert_allclose(memory.field,disk.field,rtol=1.e-7,atol=1.e-11)
                info = disk.diagnostics[0]
                self.assertGreater(info['estimated_disk_bytes'],0)
                self.assertIn('single-disk',info['factors'])
                self.assertFalse(list(Path(tmp).iterdir()))
            with self.assertRaises(ValueError):
                solve(**kw,options=dict(opts,scratch_dir=Path(tmp)/'no'))

    def test_stop_with_scratch_in_use(self):
        from unittest.mock import patch
        import fullwave.disk
        with TemporaryDirectory() as folder:
            state = []
            create = fullwave.disk.Files.new
            def observe(self):
                f = create(self)
                state.append(f)
                return f
            with patch.object(fullwave.disk.Files,'new',observe):
                for algorithm in ('dense','hierarchical'):
                    mark = len(state)
                    with self.assertRaises(InterruptedError):
                        solve(box([0.]*3,[.1]*3),[.6],[0.],progress=None,
                              options=dict(minimum=130,scratch_dir=folder,algorithm=algorithm),
                              cancel=lambda: len(state)>mark)
                    self.assertGreater(len(state),mark)
            self.assertTrue(state)
            self.assertTrue(all(f.closed for f in state))
            self.assertFalse(list(Path(folder).iterdir()))

    def test_interrupt_inside_transfer(self):
        import io
        from fullwave.disk import _read,_write
        class Partial(io.BytesIO):
            def readinto(self,target):
                return super().readinto(target[:5])

            def write(self,source):
                return super().write(source[:5])
        data = np.arange(7,dtype=np.float64)
        for transfer in (_read,_write):
            f = Partial(data.tobytes())
            with self.assertRaises(InterruptedError):
                transfer(f,np.zeros_like(data),lambda:f.tell()>10)
            self.assertEqual(f.tell(),15)

    def test_reports(self):
        output = []
        stats = Stats(progress=output.append)
        stats.notify('Assembled',12,1000)
        self.assertFalse(output)
        stats.last -= 60.
        stats.notify('Assembled',20,1000,250000000)
        stats.notify('Solving',1,8,force=True)
        self.assertIn('20 of 1,000',output[0])
        self.assertIn('0.25 GB',output[0])
        self.assertIn('1 of 8',output[1])
