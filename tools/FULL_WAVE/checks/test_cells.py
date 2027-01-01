"""Check planar column flux against analytic cells, permutations and subdivisions."""
from itertools import permutations
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from fullwave import solve
from fullwave.native import cell_flux
from fullwave.topology import signed_volume
from fullwave.volume import fraction
from orchestration.checks.full_wave.bodies import box
from .cell_measure import problem,regular_box
from .ordered_solids import job


class CellTests(unittest.TestCase):
    def test_exact(self):
        for s in ('block','partial','simplex','post','tetra'):
            t,shape,q,total = problem(s,19)
            with self.subTest(s=s):
                f = fraction(t,shape,np.zeros(3),1.)
                np.testing.assert_allclose(f,q,atol=2.e-12,rtol=0.)
                self.assertLess(abs(f.sum()/total-1.),3.e-14)
                # Translate away from the origin and vary physical cell size.
                a = np.array([-.36,.68,.12])
                np.testing.assert_allclose(fraction(a+t*.031,shape,a,.031),f,atol=8.e-14)

    def test_boundaries(self):
        for a,b in [([0,0,0],[5,7,9]),([2,1,3],[4,4,8]),([-1,-1,-1],[0,7,9]),
                    ([0,0,-3],[9,11,0]),([-15,-48,-6],[14,15,10]),
                    ([1.2,-2.,2.4],[7.5,8.,2.4+1.e-6]),
                    ([1.1,1.1,3.],[2.2,4.4,9.]),([1.,1.,9.],[4.,6.,16.])]:
            t,y = regular_box(a,b,(5,7,9))
            np.testing.assert_allclose(fraction(t,(5,7,9),np.zeros(3),1.),y,atol=2.e-14)
        with self.assertRaisesRegex(ValueError,'fill'):
            fraction(box([0,0,0],[3,3,3])[:,::-1],(4,4,4),np.zeros(3),1.)

    def test_rotations(self):
        t = box([-.4,-.21,-.13],[.4,.22,.14])
        for angle in [[17,43,111],[0,0,90],[90,30,0],[89.9999999,120.,0.]]:
            rot = Rotation.from_euler('xyz',angle,degrees=True).as_matrix()
            u = .5+t@rot
            shape = (17,)*3
            reference = fraction(u,shape,np.zeros(3),1./17.)
            np.testing.assert_allclose(reference.sum()/17.**3,signed_volume(t),rtol=2.e-14)
            for perm in permutations([0,1,2]):
                reflected = np.linalg.det(np.eye(3)[list(perm)])<0
                v = u[:,:,perm]
                if reflected:
                    v = v[:,::-1]
                f = fraction(v,shape,np.zeros(3),1./17.)
                np.testing.assert_allclose(f,reference.transpose(perm),atol=2.e-13,rtol=0.)

    def test_splits(self):
        t,shape,_,total = problem('shell',24)
        f = fraction(t,shape,np.zeros(3),1.)
        self.assertLess(abs(f.sum()/total-1.),3.e-14)
        # Each triangle becomes three nonmatching triangles with the
        # same exact surface. The subtraction must cancel cell by cell.
        v = np.concatenate([np.stack((t[:,j-1],t[:,j],t.mean(1)),axis=1) for j in range(3)])
        np.testing.assert_allclose(fraction(v,shape,np.zeros(3),1.),f,atol=2.e-14,rtol=0.)
        q = fraction(np.concatenate([v[:,::-1],t]),shape,np.zeros(3),1.)
        self.assertLess(q.max(),3.e-14)

    def test_contract(self):
        t = box([0,0,0],[3,3,3])
        for bad in [np.array(1.),t[0],t[:0],np.full_like(t,np.inf,dtype=float),t+1.e15]:
            with self.assertRaises(ValueError):
                cell_flux(bad,(4,4,4),None)
        for shape in [(4,-1,3),(4,2),(15.2,8,9),(5,2**29,2**29)]:
            with self.assertRaises(ValueError):
                cell_flux(t,shape,None)
        n = 0
        def cancel():
            nonlocal n
            n += 1
            return n==3
        with self.assertRaises(InterruptedError):
            fraction(np.tile(t,(500,1,1)),(4,4,4),np.zeros(3),1.,cancel=cancel)

    def test_shared(self):
        args = job('directional','standard')
        args['options']['volume_cells'] = 12
        args.update(azimuths=[11.],elevations=[12.])
        a = solve(**args,progress=None)
        self.assertGreater(abs(a.field).max(),1.e-5)
        d = a.diagnostics[0]
        target = d['solid_partition']['volume_m3']
        self.assertEqual(set(target),set(d['cell_fractions']))
        for name,values in d['cell_fractions'].items():
            self.assertLess(values['relative_error'],1.e-13)
            self.assertAlmostEqual(values['grid_m3'],target[name],places=13)
