"""Conforming offsets for unlike coating stacks and shared seam heights."""
import unittest
import numpy as np
from fullwave import solve
from fullwave.regions import coat,prepare_regions,sides,incidence_sign
from fullwave.topology import signed_volume
from orchestration.checks.full_wave import bodies
from .test_regions import divided_box


def build(t,labels,stacks):
    specs = [dict(minus='pec',plus='air',
                  layers=[dict(material=m,thickness_m=d) for m,d in s]) for s in stacks]
    media = {'a':dict(eps=[2.2,-.1]),'b':dict(eps=2.8,mu=[1.1,-.03]),'c':dict(eps=[1.9,-.06])}
    x,b,p = coat(t,labels,specs,media)
    m,has_seam = prepare_regions(x,b,p)
    volumes = {}
    for material in ('a','b','c','pec'):
        sign = np.array([incidence_sign(pair,material) for pair in sides(p)])[m.block]
        if sign.any():
            skin = np.concatenate([m.triangles[sign<0],m.triangles[sign>0,::-1]])
            volumes[material] = signed_volume(skin)
    return specs,media,p,volumes,has_seam


class Stacks(unittest.TestCase):
    def test_paired_wedge(self):
        # Sharp 11.4 degree leading edge. The miter is just over ten
        # thicknesses on this geometry, so require an explicit choice.
        pts = np.array([[0.,0.,0.],[.1,-.01,0.],[.1,.01,0.]])
        pts = np.vstack([pts,pts+[0.,0.,.05]])
        t = pts[[[0,2,1],[3,4,5],[0,1,4],[0,4,3],[1,2,5],[1,5,4],[2,0,3],[2,3,5]]]
        spec = dict(minus='pec',plus='air',
                    layers=[dict(material='a',thickness_m=.0006),dict(material='b',thickness_m=.0004)])
        args = dict(mesh=t,frequencies=[.65],azimuths=[0.,28.],progress=None,
                    blocks={'*':spec},materials={'a':dict(eps=[2.3,-.11]),'b':dict(eps=[2.3,-.11])})
        opts = dict(minimum=100,threads=1)
        with self.assertRaisesRegex(ValueError,'fold or tip'):
            solve(**args,options=opts,plan=True)
        opts['miter_limit'] = 12.
        result = solve(**args,options=opts)
        self.assertTrue(any('Paired coating' in x for x in result.diagnostics[0]['notes']))
        self.assertLess(result.diagnostics[0]['reciprocity_relative_peak'],.002)
        spec['layers'] = [dict(material='a',thickness_m=.001)]
        single = solve(**args,options=opts)
        np.testing.assert_allclose(result.field,single.field,atol=2.e-12)

    def test_layer_at_distant_origin(self):
        from fullwave.symmetry import detect
        from fullwave.topology import contacts
        t = bodies.box([0.]*3,[.1]*3)+[15.,21.,-.7]
        media = {'a':dict(eps=2.2),'b':dict(eps=2.9)}
        layers = [dict(material=k,thickness_m=.0001) for k in media]
        _,_,_,stack = coat(t,np.zeros(len(t),int),[dict(minus='pec',plus='air',layers=layers)],
                           media,layout=True)
        mesh = stack.remesh(detect(stack.base),.035,grading=.75,fit=True,cancel=None,max_faces=5000)
        self.assertEqual(len(contacts(mesh,None)),0)
        self.assertEqual(len(set(np.bincount(mesh.block))),1)
        for i in range(3):
            v = signed_volume(mesh.triangles[mesh.block==i])
            self.assertAlmostEqual(v,(.1+.0002*i)**3,places=13)

    def test_step(self):
        t,labels,_ = divided_box()
        t = t[:-2]
        labels = np.where(t.mean(1)[:,2]>.049,labels[:-2]+1,0)
        stacks = [[],[('a',.01),('b',.02)],[('c',.02)]]
        specs,media,p,volumes,joint = build(t,labels,stacks)
        self.assertTrue(joint)
        for pair in [('a','c'),('b','c'),('b','air')]:
            self.assertIn(pair,sides(p))
        np.testing.assert_allclose([volumes[k] for k in ['a','b','c','pec']],
                                   [.0001,.0002,.0002,.002],rtol=1.e-12)
        names = ('metal','thick','thin')
        result = solve((t,labels,names),[.41],[17.,53.],[0.,28.],blocks=dict(zip(names,specs)),
                       materials=media,options=dict(minimum=80,threads=1),progress=None)
        self.assertTrue(np.isfinite(result.field).all())
        self.assertLess(result.diagnostics[0]['reciprocity_relative_peak'],.002)

    def test_corner(self):
        t = bodies.box([0.]*3,[.1]*3)
        labels = np.zeros(len(t),int)
        for i,idx in enumerate([[5,11],[3,9],[1,7]],1):
            labels[idx] = i
        stacks = [[],[('a',.002),('b',.009)],[('c',.006)],[('a',.009)]]
        _,_,_,volumes,joint = build(t,labels,stacks)
        self.assertTrue(joint)
        self.assertTrue(all(v>0. for v in volumes.values()))
        self.assertAlmostEqual(volumes['pec'],.001,places=14)
        # Common miter directions at the three positive-coordinate box faces.
        # The sum is the integral of (side + depth)^2 on each covered face.
        expected = sum(((.1+d)**3-.1**3)/3 for d in [.011,.006,.009])
        self.assertAlmostEqual(sum(volumes.values())-.001,expected,places=14)

    def test_fused_support(self):
        t = bodies.odd_meshes()['box_stands_on_box']
        _,_,_,v,_ = build(t,np.zeros(len(t),int),[[('a',.001)]])
        self.assertAlmostEqual(v['pec'],.009,places=14)
        self.assertGreater(v['a'],0.)


if __name__=='__main__':
    unittest.main()
