"""Check work-file quantization, padding and allocator failure paths."""
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np
from fullwave.disk import Files,Packed,Spool,Stored
from .quantize import rounded


class TestPack(TestCase):
    def test_abi_alignment_rounding_and_corruption(self):
        from .codec_portable import dll,run
        result = run(dll())
        self.assertGreater(result['samples'],32000)
        self.assertLessEqual(result['worst'],4.1e-7)

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.files = Files(tmp.name)
        self.addCleanup(self.files.close)
        self.rng = np.random.default_rng(381)

    def data(self,shape,order='C'):
        x,y = self.rng.standard_normal((2,*shape))
        return np.array(x+1j*y,dtype=np.complex64,order=order)

    def test_sizes_and_round_trip(self):
        for order in ['C','F']:
            for shape in [(0,0),(5,1),(4,4),(17,9),(1,32),(1011,529)]:
                with self.subTest(order=order,shape=shape):
                    a = self.data(shape,order)
                    expected,size = rounded(a,24,32)
                    self.assertEqual(Packed.size(a),size)
                    spool = Spool(self.files,size)
                    piece = Packed(spool,a)
                    self.assertEqual(piece.nbytes,a.nbytes)
                    self.assertEqual(spool.room,0)
                    b = piece.read()
                    np.testing.assert_array_equal(b,expected)
                    self.assertEqual(a.flags.f_contiguous,b.flags.f_contiguous)
                    self.assertLessEqual(spool.pack_error,4.1e-7)
                    if a.size:
                        self.assertEqual(spool.report()['pack_input_bytes'],a.nbytes)
                        self.assertEqual(spool.report()['pack_output_bytes'],size)
                        with self.assertRaisesRegex(ValueError,'disk space'):
                            Packed(Spool(self.files,size-1),a)
                    piece.release()
                    self.assertEqual(spool.live,0)
                    with self.assertRaisesRegex(ValueError,'released'):
                        piece.read()
                    with self.assertRaisesRegex(ValueError,'twice'):
                        piece.release()

    def test_input_and_extreme_values(self):
        spool = Spool(self.files,4096)
        a = self.data((8,4))
        for bad in (a.astype(complex),a[:,1:],a.ravel()):
            with self.assertRaisesRegex(ValueError,'contiguous'):
                Packed(spool,bad)
        for x in (np.nan,np.inf,-np.inf):
            a[0,0] = x
            with self.assertRaisesRegex(ValueError,'precision'):
                Packed(spool,a)
        for x in (0.,np.finfo('f').smallest_subnormal,np.finfo('f').tiny,np.finfo('f').max):
            a[:] = complex(-x,x)
            a[::2] = 0.
            p = Packed(spool,a)
            np.testing.assert_array_equal(a,p.read())
            p.release()
        self.assertEqual(spool.live,0)

    def test_partial_reads(self):
        # The boundary cuts both encoded groups and 1 Mi-component chunks.
        for cls in (Stored,Packed):
            for order in ('C','F'):
                with self.subTest(cls=cls,order=order):
                    a = self.data((881,897),order)
                    spool = Spool(self.files,2*a.nbytes)
                    p = cls(spool,a)
                    expected = p.read()
                    size = a.shape[int(order=='F')]
                    for n in [0,1,13,256,584,585,596,size-1,size]:
                        previous = spool.loaded
                        part = p.read(n)
                        ref = expected[:n] if order=='C' else expected[:,:n]
                        np.testing.assert_array_equal(part,ref)
                        self.assertEqual(spool.loaded-previous,
                                         Packed.size(part) if cls is Packed else part.nbytes)
                    for invalid in [-1,size+1,12.5]:
                        with self.assertRaisesRegex(ValueError,'prefix'):
                            p.read(invalid)
                    np.testing.assert_array_equal(expected,p.read())
                    p.release()
                    self.assertEqual(spool.live,0)
                    with self.assertRaisesRegex(ValueError,'released'):
                        p.read(1)

    def test_split_across_extents(self):
        spool = Spool(self.files,300)
        a = self.data((4,4))
        parts = [Packed(spool,a) for _ in range(3)]
        parts[0].release()
        parts[2].release()
        b = self.data((7,4))
        p = Packed(spool,b)
        self.assertEqual(len(p.buffers[0].spans),2)
        np.testing.assert_array_equal(rounded(b,24,32)[0],p.read())
        np.testing.assert_array_equal(rounded(a,24,32)[0],parts[1].read())
        p.release()
        parts[1].release()
        self.assertEqual(spool.holes,[(0,300)])

    def test_interruption_during_second_write(self):
        a = self.data((1025,512))
        spool = Spool(self.files,Packed.size(a))
        counter = iter([False,False,False,True])
        spool.cancel = lambda: next(counter)
        with self.assertRaises(InterruptedError):
            Packed(spool,a)
        self.assertEqual(spool.live,0)
        spool.cancel = None
        a[-1,-1] = np.nan
        with self.assertRaisesRegex(ValueError,'precision'):
            Packed(spool,a)
        self.assertEqual(spool.live,0)
        a[-1,-1] = 0.
        b = Packed(spool,a)
        spool.cancel = lambda: True
        with self.assertRaises(InterruptedError):
            b.read()
        b.release()
        self.assertEqual(spool.live,0)

    def test_bad_byte_stream(self):
        spool = Spool(self.files,100)
        p = Packed(spool,self.data((4,4)))
        spool.fp.seek(4)
        spool.fp.write(bytes([0,0,128]))
        with self.assertRaisesRegex(ValueError,'Invalid'):
            p.read()
        p.release()
