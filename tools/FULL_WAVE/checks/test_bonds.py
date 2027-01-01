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

    def test_canonical_exterior(self):
        from fullwave.solver import _model,Options
        for tag in ('pair','opposite','partition'):
            controls = []
            for mode in ('blocked','labeled','shuffled'):
                t,labels,_ = shape(tag,mode,819,same_rotation=True)
                if labels is None:
                    labels = np.zeros(len(t),int)
                names = tuple(map(str,range(labels.max()+1)))
                base = prepare_pec(t,labels)
                # Preserve original ownership in the geometry function.
                self.assertTrue(base.joined)
                self.assertEqual(len(np.unique(base.block)),len(names))
                scene = _model(t,labels,names,None,{},'.',Options(),None,.83)
                np.testing.assert_array_equal(scene.mesh.block,0)
                controls.append(scene.mesh.triangles)
            for x in controls[1:]:
                np.testing.assert_array_equal(controls[0],x)

    def test_explicit_surface_seam(self):
        from fullwave.solver import _model,Options
        t = box([0.,0.,0.],[1.,1.,1.])
        labels = np.arange(len(t))%2
        names = ('a','b')
        specs = {'a':dict(minus='pec',plus='air',impedance=30.),
                 'b':dict(minus='pec',plus='air')}
        scene = _model(t,labels,names,specs,{},'.',Options(),None,.83)
        self.assertFalse(scene.mesh.joined)
        np.testing.assert_array_equal(scene.mesh.block,labels)

    def test_external_frame(self):
        from .ordering import field
        answers = []
        for mode in ('blocked','labeled','shuffled'):
            t,labels,_ = shape('pair',mode,819,same_rotation=True)
            result = field(t,labels)
            self.assertIn('joined bare PEC exterior',' '.join(result.diagnostics[0]['notes']))
            answers.append(result.field)
        for answer in answers[1:]:
            np.testing.assert_allclose(answer,answers[0],atol=1.e-12,rtol=1.e-11)

    def test_invisible_block_does_not_return(self):
        from fullwave import solve
        t,_,_ = shape('pair','blocked',819,same_rotation=True)
        # An air-to-air block can even be open. A second pass over all
        # input triangles would add it back and spoil the exterior.
        triangles = np.concatenate([t,t[:1]+[0.,.5,0.]])
        item = (triangles,np.arange(len(triangles))//len(t),('metal','invisible'))
        blocks = {'metal':dict(minus='pec',plus='air'),'invisible':dict(minus='air',plus='air')}
        record, = solve(item,[.83],[30.],blocks=blocks,options={'minimum':320},plan=True,progress=None)
        self.assertGreater(record['dof'],0)
        self.assertNotIn('Working frame from the joined',' '.join(record['notes']))

    def test_real_gap(self):
        a = box([0.]*3,[1.]*3)
        t = np.r_[a,a+[1.+1.e-7,0.,0.]]
        m = prepare_pec(np.random.default_rng(825).permutation(t))
        self.assertEqual(len(orient(m)[1]),2)
        with self.assertRaises(ValueError):
            conforming(t,None,None,None)

    def test_partial_matches(self):
        from .nonmatching import build,CASES,REJECT
        for tag in CASES:
            t,b,(v,s,x,y) = build(tag,'mixed',209)
            with self.subTest(tag=tag):
                if tag in REJECT:
                    with self.assertRaises(ValueError):
                        prepare_pec(t,b)
                    continue
                m = prepare_pec(t,b)
                _,closed = orient(m)
                self.assertTrue(closed.all())
                self.assertEqual(len(closed),1+(tag=='gap'))
                self.assertFalse(len(contacts(m)))
                a = m.triangles
                self.assertAlmostEqual(signed_volume(a)/v,1.,places=10)
                area = .5*norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])).sum()
                self.assertAlmostEqual(area/s,1.,places=10)
                np.testing.assert_allclose(winding(a,x),y,atol=1.e-9)
                if tag!='gap':
                    self.assertTrue(m.joined)
                    with self.assertRaises(ValueError):
                        prepare_pec(t,b,join=False)

    def test_anonymous_groups_require_closure(self):
        from .nonmatching import build
        from fullwave.topology import separate_solids
        t,b,_ = build('edge-touch','mixed',211)
        with self.assertRaises(ValueError):
            separate_solids(t,b,None,None)
        m,part,hits = separate_solids(t,b,None,None,recover=True)
        self.assertEqual(len(np.unique(part)),2)
        self.assertTrue(len(hits))
        self.assertIn('ordinary two-face',' '.join(m.notes))
        with self.assertRaises(ValueError):
            separate_solids(t[:-1],b,None,None,recover=True)
        with self.assertRaises(InterruptedError):
            separate_solids(t,b,None,lambda:True,recover=True)

    def test_nested_union(self):
        inside = box([.1,.1,.1],[.2,.2,.2])
        a = box([0.]*3,[1.]*3)
        t = np.r_[a,inside,a+[.4,.6,.8]]
        m = prepare_pec(t)
        self.assertEqual(len(orient(m)[1]),1)
        self.assertAlmostEqual(signed_volume(m.triangles),2.-.6*.4*.2,places=12)
