"""Symmetry of a sampled volume including magnetic tensors and translation."""
import unittest
import numpy as np

from fullwave import solve
from fullwave.files import frame
from fullwave.grid_symmetry import detect,fields,representatives
from .volume_orbits import job


class GridSymmetry(unittest.TestCase):
    def test_closure_near_tolerance(self):
        # Two neighboring axis interchanges pass. Swapping the first
        # and last axis fails, so it must not occur as a product either.
        shape = (3,3,3)
        a = np.argwhere(np.ones(shape))
        chi = np.tile(np.diag([1.,1.+1.5e-13,1.+3.e-13]),(len(a),1,1,1))
        ops,err = detect(shape,a,chi,None)
        self.assertEqual(len(ops),16)
        self.assertLessEqual(err,2.e-13)
        for u in ops:
            for v in ops:
                w = u.T@v
                self.assertTrue(np.any(np.all(w==ops,axis=(1,2))))
                self.assertLessEqual(abs(w@chi@w.T-chi).max(),2.e-13)

    def test_constitutive(self):
        shape = (3,3,3)
        a = np.argwhere(np.ones(shape))
        chi = np.tile(np.eye(3),(len(a),2,1,1)).astype(complex)
        def order():
            return len(detect(shape,a,chi,None)[0])
        self.assertEqual(order(),48)
        chi[:,-1,2,2] = 1.01-.31j
        self.assertEqual(order(),16)
        chi[:,-1,0,0] = 1.1
        self.assertEqual(order(),8)
        chi[:,0,0,1] = chi[:,0,1,0] = .2
        self.assertEqual(order(),4)
        chi[:,1,1,1] += a[:,1]
        self.assertEqual(order(),2)
        chi[0,0,2,2] += 1.e-9
        self.assertEqual(order(),1)
        chi[0,0,2,2] -= 1.e-9
        a,chi = a[1:],chi[1:]
        self.assertEqual(order(),1)

    def test_weak_property(self):
        shape = (3,4,5)
        a = np.argwhere(np.ones(shape))
        chi = np.tile(np.eye(3),(len(a),2,1,1))
        chi[:,1] *= 1.e-12
        chi[0,1,1,1] += 1.e-15
        self.assertEqual(len(detect(shape,a,chi,None)[0]),1)

    def test_uniform_update_breaks_grid_symmetry(self):
        shape = (4,4,4)
        a = np.argwhere(np.ones(shape))
        chi = np.tile(np.eye(3),(len(a),2,1,1))*1.e-5
        def order(b):
            return len(detect(shape,a,chi,None,mean_update=b/len(a))[0])
        self.assertEqual(order(.1*np.eye(3)),48)
        self.assertEqual(order(np.diag([.04,-.03,-.01])),8)
        # A very small difference per cell can accumulate coherently.
        b = np.array([[.04,.003,.02],[.003,-.03,-.01],[.02,-.01,-.01]])
        self.assertEqual(order(b*1.e-10),2)
        self.assertEqual(order(b*1.e-14),48)

    def test_turn(self):
        shape = (4,4,4)
        a = np.argwhere(np.ones(shape))
        x = a-1.5
        chi = (np.eye(3)+x[:,:,None]*x[:,None,:])[:,None]
        g,error = detect(shape,a,chi,None)
        self.assertEqual(len(g),48)
        self.assertEqual(error,0.)
        # Include arbitrary rotations of the two tangent bases, including
        # the pole where bearing and polarization orientation separate.
        r,p = frame([34.,0.,10.,173.,-56.,-42.,-90.],[22.,90.,90.,90.,22.,-90.,0.])
        u = np.deg2rad([0,24,39,63,116,165,180])
        p = np.stack([np.cos(u),np.sin(u),-np.sin(u),np.cos(u)],1).reshape(-1,2,2)@p
        k = 8.2
        center = np.array([2.7,.44,-3.2])
        def evaluate(r,p):
            z = (p*(r*r)[:,None,:])@p.transpose(0,2,1)
            phase = np.exp(2j*k*(r@center))
            return phase[:,None]*z[:,[0,1,0,1],[0,1,1,0]],8,0.
        log = []
        value,_,_ = fields(g,center,k,r,p,evaluate,1.e-7,log,None)
        self.assertEqual(log[0]['orbits'],2)
        self.assertLess(log[0]['solved'],len(r))
        np.testing.assert_allclose(value,evaluate(r,p)[0],atol=1.e-13)

    def test_fallback(self):
        r,p = frame(np.arange(0.,360.,10.),[14.])
        g = np.array([np.eye(3),np.diag([-1.,-1.,1.])])
        take,inv,_ = representatives(g,r,p,None)
        self.assertEqual(len(take),18)
        self.assertEqual(take[0],0)
        # A genuine asymmetric response passed a false symmetry label.
        # Compare every affected direction to an independent solve.
        seen = []
        def asymmetric(r,p):
            seen.extend(r.tolist())
            return (r[:,0,None]+2.)*np.array([1.,.4,.1j,.1j]),len(seen),1.e-9
        log = []
        value,it,err = fields(g,np.zeros(3),1.,r,p,asymmetric,1.e-7,log,None)
        self.assertTrue(log[0]['fallback'])
        self.assertEqual(it,len(r))
        self.assertEqual(len(set(map(tuple,seen))),len(r))
        np.testing.assert_array_equal(value,asymmetric(r,p)[0])

    def test_all_channels(self):
        for case in ['cube','turned','graded','skew']:
            with self.subTest(case=case):
                args = job(case,12,4,.72)
                d = solve(**args)
                args['options'].update(symmetry=False)
                ref = solve(**args)
                detail = d.diagnostics[0]
                self.assertEqual(detail['volume_symmetry']['order'],
                                 dict(cube=48,turned=2,graded=4,skew=1)[case])
                if case!='skew':
                    self.assertLess(detail['independent_looks'],ref.field[...,0].size)
                np.testing.assert_allclose(d.field,ref.field,atol=2.e-10,rtol=1.e-6)

    def test_off_grid(self):
        args = job('cube',120,4,.72)
        d = solve(**args)
        info = d.diagnostics[0]
        self.assertFalse(info['angular']['fallback'])
        self.assertLess(info['independent_looks'],info['angular']['evaluated_looks'])
        n = info['angular']['samples_per_cut']
        self.assertEqual(n%4,0)
        a = np.asarray(args['azimuths'])[info['angular']['held_indices']]*n/360.
        self.assertTrue((abs(a-np.rint(a))>.01).all())
        args['azimuths'] = list(np.arange(0.,360.,30.))
        args['options'].update(symmetry=False,angular_interpolation=False)
        np.testing.assert_allclose(d.field[::10],solve(**args).field,rtol=1.e-5,atol=2.e-9)

    def test_direct_checks(self):
        for setting in ('verify','bistatic'):
            args = job('cube',4,4,.72)
            if setting=='verify':
                args['options'].update(verify=True)
            else:
                args.update(transmitter=(31.,17.))
            info = solve(**args).diagnostics[0]
            self.assertNotIn('volume_symmetry',info)
            self.assertNotIn('volume_symmetry',info.get('coarser',{}))


if __name__=='__main__':
    unittest.main()
