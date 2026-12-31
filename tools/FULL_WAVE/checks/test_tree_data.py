"""Verify the frozen-operator benchmark against an uncompressed D4 problem."""
import tempfile
from pathlib import Path
import unittest
import numpy as np

from fullwave.axial import assemble_stream
from fullwave.hierarchy import plan
from fullwave.direct import Stats

from .test_axial import Synthetic
from .tree_data import pack,load,apply,audit


class Frozen(unittest.TestCase):
    def test_roundtrip(self):
        rng = np.random.default_rng(9385)
        for symmetric in [False,True]:
            op = Synthetic(n=288)
            if symmetric:
                op.v = op.u.copy()
            dims = [len(q.rows) for q in op.blocks]
            cfg = plan(op.size,dims,5,1,'auto',1.e-5,128,800_000_000,
                       axial_rows=op.n,symmetric=symmetric)
            stats = Stats()
            matrices = assemble_stream(op,op.blocks,1,None,stats,cfg)
            i = int(np.argmax(dims))
            h,g = matrices[i],op.blocks[i]
            x = rng.normal(size=(len(h),5))+1j*rng.normal(size=(len(h),5))
            info = dict(ghz=1.,sector=i,unknowns=op.size,kind='test',threads_input=1)
            with tempfile.TemporaryDirectory() as root:
                name = Path(root)/'frozen.npz'
                np.savez(name,**pack(h,info,x,x.conj()))
                out,b,w,meta = load(name)
            self.assertEqual(info,meta)
            np.testing.assert_array_equal(b,x)
            np.testing.assert_array_equal(w,x.conj())
            np.testing.assert_allclose(apply(h,x),apply(out,x),rtol=1.e-12,atol=1.e-12)
            answer = out.solve(b,Stats(),None)
            for p in g.lifts:
                diff = op.apply(p@answer)-p@b
                self.assertLess(np.linalg.norm(diff)/np.linalg.norm(p@b),5.e-6)
            check = audit(h,b,answer)
            self.assertLess(check['full_residual'],5.e-6)
            self.assertLess(check['independent_defect'],5.e-6)
