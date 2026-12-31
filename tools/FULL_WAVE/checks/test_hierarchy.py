import unittest
import numpy as np

from fullwave.hierarchy import Hierarchy, Budget, Settings
from fullwave.direct import Stats
from fullwave import solve
from orchestration.checks.full_wave import bodies


class LowRank(unittest.TestCase):
    def test_compact_sector(self):
        from fullwave.hierarchy import compact_piece
        rng = np.random.default_rng(7192)
        def random(m,n):
            return rng.normal(size=(m,n))+1j*rng.normal(size=(m,n))
        q = np.linalg.qr(random(290,120))[0]
        a = random(120,19)@random(19,778)+random(120,778)*3.e-8
        info = dict(compacted=0,compact_input_bytes=0,compact_output_bytes=0,compact_remainder=0.)
        for dtype,tol in [(np.complex64,1.e-5),(np.complex128,1.e-7)]:
            cfg = Settings(dtype,tol,512,96,Budget(100_000_000),None)
            u,v = q.astype(dtype),a.astype(dtype)
            p = compact_piece(u,v,cfg,info)
            self.assertIsNotNone(p)
            self.assertLess(p.bytes,.45*(u.nbytes+v.nbytes))
            expected = q@a
            self.assertLess(np.linalg.norm(expected-p.full())/np.linalg.norm(expected),tol)
            self.assertEqual(p.bytes,cfg.budget.bytes)
            # Independent random columns should be retained uncompressed.
            self.assertIsNone(compact_piece(u,random(*v.shape).astype(dtype),cfg,info))
        self.assertEqual(info['compacted'],2)
        self.assertLess(info['compact_output_bytes'],info['compact_input_bytes'])
        self.assertLess(info['compact_remainder'],4.e-6)

    def test_stream(self):
        n = 1139
        rng = np.random.default_rng(7305)
        a = (rng.normal(size=(n,21))@rng.normal(size=(21,n))+
             1j*rng.normal(size=(n,11))@rng.normal(size=(11,n)))/n
        a += np.diag(1.+rng.random(n))
        # Include a locally dense near-field diagonal block.
        a[:260,:260] += .02*rng.normal(size=(260,260))
        b = rng.normal(size=(n,7))+1j*rng.normal(size=(n,7))
        order = rng.permutation(n)
        for dtype,tol in ((np.complex64,2.e-5),(np.complex128,1.e-9)):
            cfg = Settings(dtype,tol,350,48,Budget(1.e8),None)
            h = Hierarchy(order,cfg)
            for start in range(0,n,73):
                h.put(start,a[start:start+73])
            stats = Stats()
            x = h.solve(b,stats,None)
            err = np.linalg.norm(a@x[order]-b[order])/np.linalg.norm(b)
            self.assertLess(err,tol*1.5)
            self.assertLess(stats.residual,tol*2)
            self.assertGreater(cfg.budget.compressed,0)
            self.assertEqual(cfg.budget.bytes,0)

    def test_physical(self):
        a = bodies.turned(bodies.CAN,16)
        args = dict(mesh=a,frequencies=[1.],azimuths=[-75.,14.],progress=None)
        opts = dict(minimum=950,leaf_size=128)
        dense = solve(**args,options=opts)
        reduced = solve(**args,options=dict(opts,algorithm='hierarchical',precision='double'))
        np.testing.assert_allclose(reduced.field,dense.field,rtol=2.e-5,atol=1.e-7)

    def test_limit(self):
        b = Budget(400)
        b.add(200)
        with self.assertRaisesRegex(ValueError,"exceeded"):
            b.need(300)
        b.enter('substitution',300)
        b.need(100)
        self.assertEqual(b.high_water,{'assembly':500,'substitution':300})
        with self.assertRaisesRegex(ValueError,"substitution"):
            b.need(101)

    def test_cap(self):
        import tempfile
        from pathlib import Path
        a = bodies.turned(bodies.CAN,16)
        with tempfile.TemporaryDirectory() as folder:
            opts = dict(minimum=350,leaf_size=128,algorithm='hierarchical',scratch_dir=folder,
                        precision='double',scratch_gb=.001,threads=1,symmetry=False)
            args = dict(mesh=a,frequencies=[.35],azimuths=[12.],progress=None,options=opts)
            info = solve(**args,plan=True)[0]
            self.assertGreater(info['hierarchy']['forecast_disk'],1e6)
            self.assertEqual(info['estimated_disk_bytes'],1e6)
            with self.assertRaisesRegex(ValueError,'planned disk'):
                solve(**args)
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_matrix_in_two_stores(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from fullwave.disk import Files,Spool
        with TemporaryDirectory() as folder:
            opts = dict(minimum=370,leaf_size=128,algorithm='symmetric',share=0.,
                        precision='double',threads=1,symmetry=False)
            args = dict(mesh=bodies.turned(bodies.CAN,16),frequencies=[.35],
                        azimuths=[12.,38.],progress=None)
            ordinary = solve(**args,options=opts)
            result = solve(**args,options=dict(opts,scratch_dir=folder,scratch_gb=.001))
            np.testing.assert_allclose(result.field,ordinary.field,rtol=1.e-9,atol=1.e-11)
            h = result.diagnostics[0]['hierarchy']
            self.assertLessEqual(h['scratch_io']['peak_bytes'],1_000_000)
            self.assertEqual(h['scratch_io']['live_bytes'],0)
            self.assertGreater(h['axial']['resident_matrix_bytes'],0)
            self.assertLessEqual(h['axial']['resident_matrix_bytes'],h['ram_retention_limit'])
            self.assertEqual(list(Path(folder).iterdir()),[])
            files = Files(folder)
            try:
                pool = Spool(files,8000)
                cfg = Settings(np.complex128,1.e-7,128,32,Budget(1_000_000),None,pool,
                               retain_limit=4000)
                held = cfg.store(np.ones((10,50),complex))
                a = cfg.store(np.ones((10,50),complex)[:,:20])
                self.assertTrue(a.flags.owndata)
                self.assertEqual(cfg.budget.bytes,a.nbytes)
                with self.assertRaisesRegex(ValueError,'RAM allowance'):
                    cfg.store(a)
                self.assertEqual(pool.live,8000)
                held.release()
            finally:
                files.close()
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_spill_and_chunks(self):
        import tempfile
        from pathlib import Path
        a = bodies.turned(bodies.CAN,16)
        opts = dict(minimum=420,leaf_size=128,algorithm='hierarchical',precision='double',
                    threads=2,compress_rhs=False,symmetry=False,angular_interpolation=False)
        args = dict(mesh=a,frequencies=[.35],azimuths=np.arange(-60.,60.),progress=None)
        in_memory = solve(**args,options=opts)
        with tempfile.TemporaryDirectory() as folder:
            on_disk = solve(**args,options=dict(opts,scratch_dir=folder))
            self.assertEqual(list(Path(folder).iterdir()),[])
            d = on_disk.diagnostics[0]
            phases = d['hierarchy']['peak_by_phase']
            for phase,limit in zip(('assembly','factorization','substitution'),
                                   ('allocate','factor_allocate','solve_allocate')):
                self.assertLessEqual(phases[phase],d['hierarchy'][limit])
            self.assertLess(d['hierarchy']['chunk'],d['independent_looks'])
            self.assertLessEqual(d['hierarchy']['piece_bytes'],d['estimated_disk_bytes'])
            np.testing.assert_allclose(on_disk.field,in_memory.field,rtol=3.e-10,atol=1.e-11)

    def test_stored(self):
        import tempfile
        from pathlib import Path
        from fullwave.disk import Files, Spool
        with tempfile.TemporaryDirectory() as folder:
            files = Files(folder)
            try:
                store = Spool(files,2048)
                a = np.arange(21,dtype=complex).reshape(7,3)
                b = a.T.copy(order='F')
                ca,cb = store.put(a),store.put(b)
                with self.assertRaisesRegex(ValueError,'planned disk'):
                    store.put(np.zeros((154,12),complex))
                np.testing.assert_array_equal(cb.read(),b)
                np.testing.assert_array_equal(ca.read(),a)
            finally:
                files.close()
            self.assertEqual(list(Path(folder).iterdir()),[])

    def test_optional_merge(self):
        from tempfile import TemporaryDirectory
        from fullwave.disk import Files,Spool
        from fullwave.hierarchy import Piece,close_strips
        rng = np.random.default_rng(773)
        with TemporaryDirectory() as folder:
            files = Files(folder)
            try:
                pool = Spool(files,256*384*16)
                budget = Budget(500_000)
                cfg = Settings(np.complex128,1.e-8,128,32,budget,None,pool)
                record = dict(attempts=0,completed=0,partial=0,input_bytes=0,output_bytes=0)
                for compressible in [False,True]:
                    x = rng.normal(size=(256,384))+1j*rng.normal(size=(256,384))
                    if compressible:
                        x = x[:,:20]@x[:20]
                    parts = [Piece(None,pool.put(a)) for a in np.split(x,4)]
                    self.assertEqual(pool.room,0)
                    budget.enter('assembly',500_000)
                    close_strips(parts,4,cfg,record)
                    self.assertEqual(len(parts),4)
                    budget.enter('assembly',10_000_000)
                    close_strips(parts,4,cfg,record)
                    self.assertEqual(len(parts),1 if compressible else 4)
                    self.assertEqual(budget.bytes,0)
                    np.testing.assert_allclose(np.vstack([p.full() for p in parts]),x,atol=1.e-8)
                    for p in parts:
                        p.discard()
                    self.assertEqual(pool.live,0)
                self.assertEqual(record['completed'],1)
                self.assertEqual(pool.end,x.nbytes)
            finally:
                files.close()

    def test_recursive_recompression(self):
        import tempfile
        from fullwave.disk import Files,Spool
        from fullwave.hierarchy import Piece,combine
        rng = np.random.default_rng(171)
        with tempfile.TemporaryDirectory() as folder:
            files = Files(folder)
            try:
                # The uncompressed stack alone exceeds the RAM limit.
                # Check all rows of the reconstructed rectangle.
                cfg = Settings(np.complex128,1.e-8,128,32,Budget(4_500_000),None,
                               Spool(files,20_000_000))
                x = rng.normal(size=(512,12))+1j*rng.normal(size=(512,12))
                y = rng.normal(size=(12,768))+1j*rng.normal(size=(12,768))
                a = x@y
                self.assertGreater(a.nbytes,cfg.budget.limit)
                strips = [Piece(None,cfg.store(r.copy())) for r in np.split(a,16)]
                joined = combine(strips,cfg)
                self.assertEqual(strips,[])
                self.assertEqual(joined.bytes,cfg.budget.bytes)
                self.assertGreater(cfg.budget.compressed,2)
                self.assertLessEqual(cfg.budget.peak,cfg.budget.limit)
                self.assertLess(np.linalg.norm(joined.full()-a)/np.linalg.norm(a),1.e-8)
            finally:
                files.close()
