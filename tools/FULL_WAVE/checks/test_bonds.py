"""Anonymous contact recovery must not turn a sheet, hole or gap into a bond."""
import unittest

import numpy as np

from fullwave.bonds import conforming
from fullwave.topology import contacts,norm,orient,prepare_pec,signed_volume,winding
from .ordering import INVALID,shape
from orchestration.checks.full_wave.bodies import box


class Bonds(unittest.TestCase):
    def exterior(self,tag,mode,seed):
        t,labels,ref = shape(tag,mode,seed)
        m = prepare_pec(t,labels)
        part,closed = orient(m)
        self.assertEqual(len(closed),1)
        self.assertTrue(closed[0])
        self.assertFalse(len(contacts(m)))
        def area(r):
            return norm(np.cross(r[:,1]-r[:,0],r[:,2]-r[:,0])).sum()*.5
        self.assertAlmostEqual(area(m.triangles)/area(ref),1.,places=12)
        self.assertAlmostEqual(signed_volume(m.triangles)/signed_volume(ref),1.,places=12)
        np.testing.assert_allclose(winding(m.triangles,ref.mean(axis=(0,1))[None]),1.,atol=2.e-13)
        return m

    def test_matching_and_alternate_triangulations(self):
        for tag in ('pair','opposite','fan','partition','brick'):
            with self.subTest(tag=tag):
                m = self.exterior(tag,'shuffled',821)
                self.assertIn('interleaved',' '.join(m.notes))

    def test_cavity_hidden_in_joined_body(self):
        for mode in ('blocked','shuffled'):
            m = self.exterior('shell',mode,822)
            self.assertIn('enclosed by PEC',' '.join(m.notes))

    def test_open_and_zero_area_contacts(self):
        for tag in INVALID:
            t,labels,_ = shape(tag,'shuffled',823)
            with self.subTest(tag=tag),self.assertRaises(ValueError):
                prepare_pec(t,labels)

    def test_do_not_erase_exterior_duplicates(self):
        t,labels,_ = shape('pair','shuffled',824)
        # A duplicated floating sheet remains invalid even if the rest
        # of the duplicated locations are valid internal interfaces.
        bad = t[0]+[.3,.2,.55]
        extra = np.concatenate((t,bad[None],bad[None,::-1]))
        with self.assertRaisesRegex(ValueError,'shielded'):
            conforming(extra,labels,None,None)
        with self.assertRaises(ValueError):
            prepare_pec(extra)
        with self.assertRaises(ValueError):
            prepare_pec(t,join=False)
        with self.assertRaises(InterruptedError):
            conforming(t,labels,None,lambda:True)

    def test_real_gap(self):
        a = box([0.]*3,[1.]*3)
        t = np.r_[a,a+[1.+1.e-7,0.,0.]]
        m = prepare_pec(np.random.default_rng(825).permutation(t))
        self.assertEqual(len(orient(m)[1]),2)
        with self.assertRaises(ValueError):
            conforming(t,None,None,None)

    def test_nested_union(self):
        inside = box([.1,.1,.1],[.2,.2,.2])
        a = box([0.]*3,[1.]*3)
        t = np.r_[a,inside,a+[.4,.6,.8]]
        m = prepare_pec(t)
        self.assertEqual(len(orient(m)[1]),1)
        self.assertAlmostEqual(signed_volume(m.triangles),2.-.6*.4*.2,places=12)
