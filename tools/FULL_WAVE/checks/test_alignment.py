import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from fullwave import solve,Options
from fullwave.alignment import align
from fullwave.cyclic import detect_profile
from fullwave.topology import prepare_pec
from fullwave.symmetry import detect
from orchestration.checks.full_wave import bodies


class Alignment(unittest.TestCase):
    def test_threefold(self):
        from checks.odd import boxes
        # The transverse second moment is repeated. The fourth harmonic
        # also vanishes, but the sixth retains the three mirror planes.
        for tri in (boxes(True),np.concatenate([
                bodies.box([-.1]*3,[.1]*3),bodies.box([0.]*3,[.2]*3)])):
            for rotation in (np.eye(3),Rotation.from_rotvec([.37,.64,-.2]).as_matrix()):
                a,frame = align(tri@rotation.T,Options())
                sym = detect(prepare_pec(a))
                self.assertGreaterEqual(sym.order,2)
                for axis in sym.axes:
                    normal = frame.axes[:,axis]@rotation
                    np.testing.assert_allclose(sorted(abs(normal)),[0,2**-.5,2**-.5],atol=1.e-11)
                if np.array_equal(rotation,np.eye(3)):
                    np.testing.assert_allclose(abs(frame.axes[:,sym.axes[0]]),[2**-.5,2**-.5,0.],atol=1.e-11)

    def test_rotated(self):
        q = Rotation.from_rotvec([.17,-.63,.51]).as_matrix()
        t = bodies.turned(bodies.CAN,36)
        v = t@q.T+[.8,-.26,.45]
        a,local = align(v,Options())
        self.assertEqual(detect_profile(prepare_pec(a)).count,36)
        np.testing.assert_allclose(a@local.axes.T+local.origin,v,atol=1.e-12)
        box = bodies.box([-.04,-.07,-.03],[.04,.07,.03])
        m,_ = align(box@q.T,Options())
        self.assertEqual(detect(prepare_pec(m)).order,8)

    def test_translation(self):
        from fullwave.files import frame
        from fullwave.materials import C0
        t = bodies.turned(bodies.CAN,24)
        options = dict(minimum=150)
        a = solve(t,[.55],[27.,43.],[9.],options=options,progress=None)
        shift = np.array([.19,.51,-.61])
        b = solve(t+shift,[.55],[27.,43.],[9.],options=options,progress=None)
        d = frame([27.,43.],[9.])[0]
        phase = np.exp(4j*np.pi*.55e9/C0*(d@shift))
        np.testing.assert_allclose(a.field*phase[:,None,None,None],b.field,atol=2.e-11)
