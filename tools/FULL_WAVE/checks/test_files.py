from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from fullwave.files import Result, read_surface_blocks, frame
from orchestration.checks.full_wave.bodies import looks_of, write_stl, box

ROOT = Path(__file__).resolve().parents[3]


class Files(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def test_vectors(self):
        az, el = np.arange(-180., 180., 9.), np.linspace(-90, 90, 40)
        r, p = frame(az, el)
        for a, b in zip([r, p[:, 0], p[:, 1]], looks_of(az, el)):
            np.testing.assert_allclose(a, b, atol=1.e-14)

    def test_surface(self):
        path = self.folder/'example.stl'
        t = box([-1.]*3, [1.]*3)
        write_stl(path, t)
        np.testing.assert_array_equal(t, read_surface_blocks(path)[0])
        path.write_text('solid sample\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\n'
                        'vertex 1 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid sample\n')
        tri = read_surface_blocks(path)[0]
        path = self.folder/'example.fac'
        path.write_text('4 1\n8 0 0 0\n2 1 0 0\n3 0 1 0\n1 -1 1 0\n1 8 2 3 1\n')
        t = read_surface_blocks(path)[0]
        self.assertEqual(len(t), 2)
        np.testing.assert_array_equal(t[:1], tri)
        path.write_text('FACET FILE\n1\nbase\n0\n4\n0 0 0\n1 0 0\n0 1 0\n-1 1 0\n'
                        '1\nfront\n2 3\n1 2 3 5\n1 3 4 3\n')
        surface, blocks, names = read_surface_blocks(path)
        np.testing.assert_array_equal(t, surface)
        np.testing.assert_array_equal(blocks, [1, 0])
        self.assertEqual(names, ('Material 3', 'Material 5'))

    def test_interrupt_reader(self):
        # A stop during netCDF decoding must stay a cancellation. In
        # particular, InterruptedError also inherits from OSError.
        directory = Path(__file__).parent/'data'
        for suffix in ('cdf1','cdf2','cdf5','nc4','nc4classic'):
            with self.subTest(suffix=suffix):
                calls = iter([False,False,True])
                with self.assertRaises(InterruptedError):
                    read_surface_blocks(directory/(suffix+'.exo'),cancel=lambda: next(calls))
        path = self.folder/'many.stl'
        # Stop after reading has started, before reaching the damaged record.
        path.write_text(('solid text\n'*5000)+'bad\n')
        for p in (path,self.folder/'indexed.facet'):
            if p!=path:
                p.write_text('3 1\n'+'# data\n'*5000+'bad row\n')
            calls = iter([False,False,True])
            with self.assertRaises(InterruptedError):
                read_surface_blocks(p,cancel=lambda: next(calls))

    def test_memory_and_scaling(self):
        from fullwave.solver import _input
        path = self.folder/'box.stl'
        t = box([-1.]*3,[1.]*3)
        write_stl(path,t)
        for source in (t,path):
            small = len(t)*80-1
            with self.assertRaisesRegex(ValueError,'memory budget'):
                _input(source,'mm',limit_bytes=small)
            coords,_,_ = _input(source,'mm',limit_bytes=small+1)
            np.testing.assert_array_equal(coords,t*.001)
        t.setflags(write=False)
        other,_,_ = _input(t,'m')
        self.assertFalse(np.shares_memory(t,other))
        np.testing.assert_array_equal(other,t)
        path = self.folder/'pieces.fac'
        path.write_text('FACET FILE\n1\nbase\n0\n4\n0 0 0\n1 0 0\n1 1 0\n0 1 0\n'
                        '1\nfront\n1 4\n1 2 3 4 1\n')
        with self.assertRaisesRegex(ValueError,'memory budget'):
            read_surface_blocks(path,limit_bytes=159)
        surface,blocks,names = read_surface_blocks(path,limit_bytes=160)
        self.assertEqual(names,('front',))
        np.testing.assert_array_equal(blocks,[0,0])
        np.testing.assert_array_equal(surface[:,1,:2],[[1,0],[1,1]])

    def test_bad_counts_and_vertices(self):
        path = self.folder/'input.fac'
        path.write_text('FACET FILE\n1\nbase\n0\n3\n0 0 0\n1 0 0\n0 1 0\n'
                        '2\nfront\n1 3\n1 2 3 1\nbad\n-1 3\n')
        with self.assertRaisesRegex(ValueError,'nonnegative'):
            read_surface_blocks(path)
        path.write_text('4 1\n0 0 0 0\n1 1 0 0\n2 0 1 0\n3 0 NaN 0\n1 0 1 2\n')
        with self.assertRaisesRegex(ValueError,'finite'):
            read_surface_blocks(path)

    def test_atomic(self):
        out = self.folder/'test.grim'
        f = np.arange(16.).reshape(2, 1, 2, 4)+1j
        r = Result(np.array([0., 1.]), np.array([0.]), np.array([1., 2.]), f, [])
        out.write_bytes(b'previous result')
        canceled = iter([False, True])
        with self.assertRaises(InterruptedError):
            r.save(out, lambda: next(canceled))
        self.assertEqual(out.read_bytes(), b'previous result')
        self.assertEqual(list(self.folder.iterdir()), [out])
        r.save(out)
        with np.load(out, allow_pickle=False) as data:
            np.testing.assert_array_equal(data['rcs_complex'], f)
            self.assertEqual(int(data['grim_format_version']), 2)
        f[0, 0, 0, 0] = np.nan
        with self.assertRaises(ValueError):
            r.save(out)

    def test_exodus_classic(self):
        from fullwave.classic import read_classic
        from fullwave.exodus import _wanted
        folder = Path(__file__).parent/'data'
        expected = np.array([[0.,0.,0.],[.1,0.,0.],[0.,.1,0.],[0.,0.,.1]])
        faces = np.array([[0,2,1],[0,1,3],[0,3,2],[1,2,3]])
        for kind in ['cdf1','cdf2','cdf5']:
            path = folder/(kind+'.exo')
            t,b,n = read_surface_blocks(path)
            np.testing.assert_array_equal(t,expected[faces])
            np.testing.assert_array_equal(b,[0,1,1,1])
            self.assertEqual(n,('face','body'))
            a,k = read_classic(path,_wanted)
            np.testing.assert_array_equal(a['connect2'],faces[1:]+1)
            self.assertEqual(k['connect2'],b'TRISHELL3')
            self.assertNotIn('time_whole',a)
        broken = self.folder/'truncated.exo'
        broken.write_bytes((folder/'cdf5.exo').read_bytes()[:-32])
        with self.assertRaisesRegex(ValueError,'netCDF'):
            read_surface_blocks(broken)

    def test_exodus_hdf5(self):
        from fullwave.h5mesh import read
        from fullwave.exodus import _wanted
        folder = Path(__file__).parent/'data'
        example = read_surface_blocks(folder/'cdf1.exo')
        for name in ['nc4','nc4classic']:
            source = folder/(name+'.exo')
            a,k = read(source,_wanted)
            self.assertEqual(k['connect2'],b'TRISHELL3')
            np.testing.assert_array_equal(a['connect2'],[[1,2,4],[1,4,3],[2,3,4]])
            t,b,n = read_surface_blocks(source)
            np.testing.assert_array_equal(t,example[0])
            np.testing.assert_array_equal(b,example[1])
            self.assertEqual(n,example[2])
            damaged = self.folder/'damaged.exo'
            block = bytearray(source.read_bytes())
            block[24] ^= 1
            damaged.write_bytes(block)
            with self.assertRaisesRegex(ValueError,'checksum'):
                read_surface_blocks(damaged)
            damaged.write_bytes(block[:18])
            with self.assertRaisesRegex(ValueError,'incomplete'):
                read_surface_blocks(damaged)

    @unittest.skipUnless((ROOT/'GRIM_Backend').is_dir(), "GRIM checkout required for interoperability")
    def test_grim(self):
        sys.path[:0] = [str(ROOT), str(ROOT/'tools/GHOST')]
        from GRIM_Backend.datasets.grid import RcsGrid
        from GRIM_Backend.geometry.surface import read_surface_blocks as other
        for name in ('assembly/example/rocket.stl', 'po/example/rocket.exo'):
            path = ROOT/'GRIM_Backend'/name
            for a, b in zip(read_surface_blocks(path), other(str(path))):
                np.testing.assert_array_equal(a, b)
        out = self.folder/'test.grim'
        f = np.arange(16.).reshape(2, 1, 2, 4)+1j
        r = Result(np.array([0., 1.]), np.array([0.]), np.array([1., 2.]), f, [])
        r.change_db = np.zeros_like(f.real)
        r.change_field = np.zeros_like(f)
        r.save(out)
        g = RcsGrid.load(str(out))
        self.assertEqual(g._storage_domain, 'raw_field')
        np.testing.assert_array_equal(g._complex, f)
        np.testing.assert_allclose(g.rcs_power, r.sigma)
        np.testing.assert_array_equal(g.polarizations, ['VV', 'HH', 'VH', 'HV'])
