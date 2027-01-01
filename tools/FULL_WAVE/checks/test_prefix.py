"""The reader for a shortened inverse cannot change the retained operator."""
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from fullwave.correction import Borrowed,borrow
from fullwave.disk import Files,Spool,Stored,Packed
from fullwave.hierarchy import Settings,Budget
from .test_defect import problem


class Prefix(TestCase):
    def test_both_orientations(self):
        rng = np.random.default_rng(812)
        with TemporaryDirectory() as tmp:
            files = Files(tmp)
            try:
                spool = Spool(files,8_000_000)
                for store in Stored,Packed:
                    for order in 'FC':
                        for axis in [0,1]:
                            with self.subTest(store=store,order=order,axis=axis):
                                z = rng.normal(size=(2,147,533))
                                a = np.array(z[0]+1j*z[1],dtype=np.complex64,order=order)
                                owner = store(spool,a)
                                full = owner.read()
                                v = Borrowed(owner,axis,127)
                                part = full[:127] if not axis else full[:,:127]
                                start = spool.loaded
                                x = v.read()
                                np.testing.assert_array_equal(x,part)
                                expect = part if axis==int(order=='F') else full
                                nbytes = Packed.size(expect) if store is Packed else expect.nbytes
                                self.assertEqual(spool.loaded-start,nbytes)
                                x[:] = 0.
                                np.testing.assert_array_equal(v.read(),part)
                                v.release()
                                with self.assertRaisesRegex(ValueError,'discarded'):
                                    v.read()
                                np.testing.assert_array_equal(owner.read(),full)
                                owner.release()
                                self.assertEqual(spool.live,0)
            finally:
                files.close()

    def test_rank_decision_at_matching_tolerance_only(self):
        with problem(scratch=True,packed=True) as (h,A,rng):
            p = h.root.upper[0]
            p.width_hint = (.01,2)
            cfg = Settings(h.cfg.dtype,.01,80,32,Budget(90_000_000),None,h.cfg.spool)
            def trial():
                tree,reserve = borrow(h.root,cfg,dict(original_width=0,retained_width=0))
                self.assertEqual(reserve,0)
                short = tree.upper[0]
                return short.q.read().shape[1],short.v.read().shape[0]
            self.assertEqual(trial(),(2,2))
            cfg.tolerance = .03
            widths = trial()
            self.assertEqual(widths[0],widths[1])
            self.assertGreater(widths[0],2)
            self.assertLess(widths[0],len(p.v))
