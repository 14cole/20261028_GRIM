"""Reciprocal pairs and transpose-symmetric current factors."""
import unittest
import contextlib
import json
import io
from .reciprocal import trial


class Symmetric(unittest.TestCase):
    def test_reciprocal_pairs(self):
        for kind in ('efie','sheet','opaque','material'):
            with self.subTest(kind=kind),contextlib.redirect_stdout(io.StringIO()) as stream:
                trial(kind,True,66,1)
                result = json.loads(stream.getvalue())
                self.assertLess(result['relative_skew'],1.e-12)
                self.assertLess(result['relative_residual'],2.e-10)

    def test_symmetric_tree(self):
        import numpy as np
        from fullwave.axial import assemble_stream
        from fullwave.hierarchy import plan
        from fullwave.direct import Stats
        from .test_axial import Synthetic
        op = Synthetic()
        op.v = op.u.copy()
        widths = [len(q.rows) for q in op.blocks]
        rng = np.random.default_rng(395)
        for precision,tol in [('double',1.e-7),('auto',1.e-5)]:
            cfg = plan(op.size,widths,7,1,precision,tol,384,800_000_000,
                       axial_rows=op.n,symmetric=True)
            stats = Stats()
            matrices = assemble_stream(op,op.blocks,1,None,stats,cfg)
            self.assertGreater(stats.axial['accepted'],0)
            self.assertLess(stats.axial['integrated_entries'],.8*stats.axial['full_entries'])
            for q,h in zip(op.blocks,matrices):
                rhs = rng.normal(size=(len(q.rows),7))+1j*rng.normal(size=(len(q.rows),7))
                sol = h.solve(rhs,stats,None)
                for lift in q.lifts:
                    diff = op.apply(lift@sol)-lift@rhs
                    self.assertLess(np.linalg.norm(diff)/np.linalg.norm(lift@rhs),tol)
            self.assertEqual(stats.hierarchy.bytes,0)

    def test_physical(self):
        import tempfile
        import numpy as np
        from fullwave.solver import _model,_preflight,Options,_input,_run
        from fullwave.files import frame
        from orchestration.checks.full_wave.bodies import box
        from dataclasses import replace
        t = box([-.13,-.2,-.025],[.13,.2,.025])
        sides = {'*':dict(minus='pec',plus='air',impedance=[100.,15.])}
        r,e = frame([0.,16.,72.],[4.,0.,-45.])
        with tempfile.TemporaryDirectory() as folder:
            opt = Options(minimum=150,algorithm='symmetric',scratch_dir=folder,
                          threads=1,precision='double',leaf_size=128)
            sc = _model(*_input(t,'m'),sides,{},'.',opt,None,.6)
            p = _preflight(sc,.6,len(r),opt,None,None)
            self.assertTrue(p.diagnostics['hierarchy']['symmetric'])
            full = _run(p,r,e,None,opt,None)
            # Reuse the same averaged quadrature but form every matrix entry.
            p.diagnostics['hierarchy'] = None
            dense = _run(p,r,e,None,replace(opt,algorithm='dense',scratch_dir=None),None)
            np.testing.assert_allclose(full,dense,atol=2.e-9)

    def test_require_reciprocity(self):
        from fullwave import solve
        from orchestration.checks.full_wave.bodies import box
        with self.assertRaisesRegex(ValueError,'nonsymmetric'):
            solve(box([0.]*3,[.08]*3),[.5],[2.],options=dict(algorithm='symmetric',minimum=64),
                  progress=None)
