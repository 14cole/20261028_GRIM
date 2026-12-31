"""A layer may need a different common diagonal at a receding junction."""
import unittest

import numpy as np
from fullwave.miter import _folded,paired_faces,split_offsets
from fullwave.topology import Mesh,normals,norm,index,edge_index


def patch(shift=(.6,-.6),heights=(0.,.25,1.)):
    p = np.array([[0.,1.,0.],[0.,0.,0.],[1.,1.,0.],[1.,0.,0.]])
    d = np.tile([0.,0.,1.],(4,1))
    d[0,:2] = shift
    f = np.array([[0,1,2],[3,2,1]])
    return Mesh(p,f,np.zeros(2,int)),d,np.array(heights)


class Miter(unittest.TestCase):
    def test_paired_split(self):
        m,d,levels = patch((-.7,.2))
        # One corner stretches two edges. Check preservation of the
        # entire planar boundary and all common edges after repeated cuts.
        base,motion,note = split_offsets(m.points,m.faces,d,levels[-1],.32,10000,None)
        self.assertIn('midpoints',note)
        for depth in levels:
            t = base+depth*motion
            self.assertLessEqual(norm(t-np.roll(t,1,axis=1)).max(),1.85*.32)
            def area(tri):
                return norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])).sum()
            self.assertAlmostEqual(area(t),area(m.triangles+depth*d[m.faces]))
            skin = index(t)
            _,_,off = edge_index(skin.faces)
            self.assertEqual(np.diff(off).max(),2)
            self.assertEqual(len(skin.points)+len(t)-len(off)+1,1)
            np.testing.assert_allclose(normals(t)[:,2],1.)
        with self.assertRaisesRegex(ValueError,'surface limit'):
            split_offsets(m.points,m.faces,d,levels[-1],.32,3,None)
        with self.assertRaises(InterruptedError):
            split_offsets(m.points,m.faces,d,levels[-1],.32,10000,lambda:True)

    def test_common_change(self):
        mesh,delta,levels = patch()
        original = mesh.points.copy()
        incoming = mesh.faces.copy()
        for m in (mesh,Mesh(mesh.points+np.array([100.,0.,3.]),
                            np.roll(mesh.faces[::-1],1,axis=1),mesh.block)):
            f,note = paired_faces(m,delta,levels,.5,None)
            self.assertIn('Replaced 1 paired',note)
            self.assertTrue(all(0 in a and 3 in a for a in f))
            self.assertFalse(_folded(m.points[f],delta[f],levels).any())
            for h in levels:
                x = m.points[f]+h*delta[f]
                np.testing.assert_allclose(normals(x)[:,2],1.)
                self.assertAlmostEqual(np.ptp(x[:,:,2]),0.)
        np.testing.assert_array_equal(mesh.points,original)
        np.testing.assert_array_equal(mesh.faces,incoming)

    def test_refuse_overrun_or_barrier(self):
        m,d,levels = patch((1.2,-1.2))
        with self.assertRaisesRegex(ValueError,'folds'):
            paired_faces(m,d,levels,.5,None)
        m,d,levels = patch()
        m.block[0] = 3
        with self.assertRaisesRegex(ValueError,'folds'):
            paired_faces(m,d,levels,.5,None)
        m.block[0] = 0
        m.points[3,2] = .04
        with self.assertRaisesRegex(ValueError,'folds'):
            paired_faces(m,d,levels,.5,None)
        with self.assertRaises(InterruptedError):
            paired_faces(m,d,levels,.5,lambda:True)

    def test_midlayer_reversal(self):
        m,d,levels = patch((0.,0.),(0.,1.))
        f,note = paired_faces(m,d,levels,.5,None)
        self.assertIs(f,m.faces)
        self.assertIsNone(note)
        # Both endpoint maps preserve orientation. Two intermediate
        # thicknesses collapse the panel and the interval between flips.
        d[:,:2] = m.points[:,:2]*np.array([-2.,-3.])
        self.assertTrue(_folded(m.triangles,d[f],levels).all())
        with self.assertRaisesRegex(ValueError,'folds'):
            paired_faces(m,d,levels,.5,None)


if __name__=='__main__':
    unittest.main()
