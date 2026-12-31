"""Material-interface sheets, excised and finite impedances."""
import contextlib
import io
import unittest
import numpy as np

from fullwave import solve
from fullwave.topology import edge_index
from orchestration.checks.full_wave import bodies
from .screen_runs import trial
from . import test_joint_symmetry


class Screens(unittest.TestCase):
    def test_exact(self):
        for z in (0.,185.+38j):
            with self.subTest(z=z),contextlib.redirect_stdout(io.StringIO()):
                result = trial(z,minimum=380)
                self.assertLess(result['relative_complex_peak'],.04)
                self.assertLess(result['worst_dB'],.25)

    def test_seams(self):
        t = bodies.box([-.08,-.06,-.05],[.08,.06,.05])
        labels = (t.mean(1)[:,0]>.079).astype(int)
        air = dict(minus='material',plus='air')
        for film in (0.,[130,14]):
            specs = {'bare':air,'screen':dict(air,sheet=film)}
            media = {'material':dict(eps=2.3)}
            p = test_joint_symmetry.JointSymmetry.compare(self,(t,labels,tuple(specs)),specs,media,4)
            _,order,off = edge_index(p.mesh.faces)
            for op in p.operator.ops:
                ej,mm = np.split(op.map.toarray(),2)
                for a,b in zip(off[:-1],off[1:]):
                    for mapping in (ej,mm):
                        np.testing.assert_array_equal(mapping[order[a:b]].sum(0),0.)
                if film==0.:
                    self.assertFalse(np.any(mm[np.repeat(p.mesh.block,3)==1]))
            rows = np.arange(p.operator.size)
            z = p.operator.submatrix(rows)
            chosen = rows[::-2]
            np.testing.assert_allclose(p.operator.submatrix(chosen,chosen), z[np.ix_(chosen,chosen)])

    def test_identical(self):
        t = bodies.ball_mesh(.1,0)
        kwargs = dict(progress=None,options=dict(minimum=140))
        separate = solve(t,[.5],[0.,48.],blocks={'*':dict(sheet=5.)},**kwargs)
        common = solve(t,[.5],[0.,48.],materials={'d':dict(eps=1.)},
                       blocks={'*':dict(minus='d',plus='air',sheet=5.)},**kwargs)
        np.testing.assert_array_equal(separate.field,common.field)
