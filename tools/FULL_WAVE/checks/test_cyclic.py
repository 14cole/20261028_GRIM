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
    def test_circular_assumption(self):
        from fullwave import solve
        from fullwave.cyclic import circular_resolution
        t = bodies.turned(bodies.CAN,24)
        g = detect_profile(prepare_pec(t))
        p,diag = circular_resolution(g,.01,20.,True,'standard')
        self.assertGreater(p.count,24)
        self.assertEqual(p.count%24,0)
        self.assertLess(diag['mesh_phase_rad'],.002)
        self.assertAlmostEqual(diag['input_sag_m'],g.points[:,0].max()*(1-np.cos(np.pi/24)))
        a=ring_mesh(p,.01,.65)
        self.assertGreater(signed_volume(a.triangles),signed_volume(t))
        from scipy.spatial import cKDTree
        self.assertLess(cKDTree(a.points).query(t.reshape(-1,3))[0].max(),1.e-12)
        def run(t,**options):
            return solve(t,[.55],[29.],options=dict(minimum=80,threads=1,**options),
                         progress=None,plan=True)[0]
        old = run(t)['rings']
        self.assertFalse(old['assume_circular'])
        self.assertEqual(old['mesh_sides'],24)
        new = run(t,smooth_rings=True)['rings']
        self.assertTrue(new['assume_circular'])
        self.assertLess(new['mesh_sag_m'],old['mesh_sag_m'])
        with self.assertRaisesRegex(ValueError,'polygon rings'):
            run(bodies.box([0.]*3,[.2]*3),smooth_rings=True)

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

    def test_angles_and_transmitter(self):
        from fullwave import solve
        t = bodies.turned(bodies.CAN,24)+np.array([1.,-.2,.5])
        opts = dict(minimum=120,threads=2)
        az = np.arange(-173,175)
        a = solve(t,[.34],az,[24.],options=opts,progress=None)
        b = solve(t,[.34],az,[24.],options=dict(opts,angular_interpolation=False),progress=None)
        stats = a.diagnostics[0]
        self.assertEqual(stats['algorithm'],'cyclic')
        self.assertFalse(stats['angular']['fallback'])
        self.assertLess(stats['independent_looks'],len(az))
        np.testing.assert_allclose(a.field,b.field,atol=1.e-10)
        c = solve(t,[.34],az[::30],[24.],transmitter=[az[90],24.],options=opts,progress=None)
        np.testing.assert_allclose(a.field[90],c.field[3],atol=1.e-11)
        with self.assertRaisesRegex(ValueError,'polygon rings'):
            solve(bodies.box([0.]*3,[.2]*3),[.3],[1.],options=dict(opts,algorithm='cyclic'),progress=None)

    def test_detect_aliasing(self):
        from fullwave.angular import sample_modes
        t = bodies.turned(bodies.CAN,24)
        g = detect_profile(prepare_pec(t))
        r,pol = frame(np.arange(-178,178),np.zeros(356))
        calls = []
        def high_harmonic(r,e):
            calls.append(len(r))
            return np.exp(500j*r[:,0])[:,None,None]*np.eye(2)
        stats = Stats()
        f,n = sample_modes(t.reshape(-1,3),1.,g,r,pol,high_harmonic,stats,None)
        self.assertTrue(stats.angular['fallback'])
        self.assertEqual(len(calls),2)
        self.assertEqual(n,sum(calls))
        np.testing.assert_allclose(f,high_harmonic(r,pol))
