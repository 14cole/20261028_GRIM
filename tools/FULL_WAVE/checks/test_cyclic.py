import unittest
import numpy as np

from fullwave.cyclic import detect_profile,ring_mesh,orbit_map,cyclic_fields
from fullwave.topology import prepare_pec,signed_volume
from fullwave.boundary import surface_system
from fullwave.direct import Stats,solve_blocks
from fullwave.assembly import waves
from fullwave.files import frame
from fullwave.symmetry import Symmetry
from orchestration.checks.full_wave import bodies


class Cyclic(unittest.TestCase):
    def test_detection(self):
        self.assertIsNone(detect_profile(prepare_pec(bodies.ball_mesh(.1,1))))
        box = bodies.box([0.]*3,[.2]*3)
        self.assertIsNone(detect_profile(prepare_pec(box)))
        t = bodies.turned(bodies.CAN,24)
        mesh = prepare_pec(t)
        g = detect_profile(mesh)
        self.assertEqual(g.count,24)
        refined = ring_mesh(g,.013,.65)
        self.assertAlmostEqual(signed_volume(refined.triangles),signed_volume(mesh.triangles),places=12)
        mesh.points[5,1] += .001
        self.assertIsNone(detect_profile(mesh))

    def test_modes(self):
        t = bodies.turned(bodies.CAN,12)+np.array([1.,-.2,.5])
        g = detect_profile(prepare_pec(t))
        m = ring_mesh(g,.115,.6)
        r,pol = frame(np.arange(-60,81,20),np.linspace(-34.,34.,8))
        for impedance in [0.,.4+.1j]:
            op,e,h,blocks = surface_system(m,Symmetry(np.zeros(3)),12.,'opaque',np.array([impedance]),.03,False)
            modes = orbit_map(m,g,np.arange(op.size//2) if impedance else None)
            f,_,_ = cyclic_fields(m,e,h,op,modes,r,pol,None,2,Stats())
            b,w = waves(m,e,12.,r,pol,share=op.share,magnetic=h,threads=2)
            ref = solve_blocks(op,blocks,b,w,threads=2)
            np.testing.assert_allclose(f,ref,atol=2.e-10)
