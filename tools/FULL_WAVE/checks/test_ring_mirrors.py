"""Physical support and field checks for mirror-symmetric polygon wedges."""
import unittest

import numpy as np
from scipy.spatial import cKDTree

from fullwave import solve
from fullwave.cyclic import detect_profile,ring_mesh
from fullwave.topology import prepare_pec,signed_volume
from orchestration.checks.full_wave import bodies
from .dihedral import centers,check_plane


class MirrorRings(unittest.TestCase):
    def test_mesh(self):
        for sides,h in [(13,.1),(16,.027),(24,.013)]:
            with self.subTest(sides=sides,h=h):
                t = bodies.turned(bodies.CAN,sides)
                g = detect_profile(prepare_pec(t))
                raw = ring_mesh(g,h,.8)
                assembled = ring_mesh(g,h,.8,mirror=True)
                check_plane(assembled,g)
                self.assertGreater(len(assembled.faces),len(raw.faces))
                self.assertAlmostEqual(signed_volume(assembled.triangles),signed_volume(t),places=12)
                # Match an independent diagonal split by physical point sets.
                trial = centers(raw,g)
                distance,perm = cKDTree(trial.points).query(assembled.points)
                self.assertLess(distance.max(),1.e-13)
                def faces(f):
                    return set(map(tuple,np.sort(f,axis=1)))
                self.assertEqual(faces(perm[assembled.faces]),faces(trial.faces))

    def test_fields(self):
        t = bodies.turned(bodies.CAN,12)[:,:,[0,2,1]]*[1.,-1.,1.]
        az,el = [0.,15.,38.],[20.,47.]
        for z in (None,[100,15]):
            model = {} if z is None else dict(blocks={'*':dict(minus='pec',plus='air',impedance=z)})
            opts = dict(quality='survey',minimum=60,threads=1,mirror_rings=True)
            def fields(tx):
                obj = solve(t,[.53],az,el,options=opts,progress=None,transmitter=tx,**model)
                self.assertTrue(obj.diagnostics[0]['rings']['mirror_rings'])
                return obj.field
            mono = fields(None)
            bi = fields((0.,20.))
            self.assertLess(abs(mono[:2,...,2:]).max(),1.e-11)
            self.assertGreater(abs(bi[2,...,2:]).max(),1.e-4)
            np.testing.assert_allclose(mono[0,0],bi[0,0],atol=2.e-12)

    def test_requires_rings(self):
        t = bodies.box([0.,0.,0.],[.02,.04,.03])
        for args,reason in [({},'polygon rings'),({'algorithm':'dense'},'mirror_rings'),
                            ({'mirror_rings':1},'true or false')]:
            with self.assertRaisesRegex(ValueError,reason):
                solve(t,[1.],[0.],options={'mirror_rings':True,**args},plan=True,progress=None)

    def test_face_limit(self):
        g = detect_profile(prepare_pec(bodies.turned(bodies.CAN,12)))
        with self.assertRaisesRegex(ValueError,'too large'):
            ring_mesh(g,1.e-11,.6,mirror=True)
