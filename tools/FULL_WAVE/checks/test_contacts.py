"""Contacts with the same vertices, different triangulations and embedded corners."""
import unittest
import numpy as np

from fullwave import solve
from fullwave.regions import material_contacts,sides,incidence_sign
from fullwave.topology import prepare_pec,contacts,signed_volume,orient
from orchestration.checks.full_wave import bodies
from .test_regions import divided_box


def adjacent(partial=False):
    a = bodies.box([-.1,-.05,-.05],[0.,.05,.05])
    b = bodies.box([0.,-.05,-.05],[.1,.05,.05])
    if partial:
        b = bodies.box([0.,-.03,-.025],[.07,.04,.036])
    t = np.concatenate([a,b])
    labels = np.repeat([0,1],[len(a),len(b)])
    specs = [dict(minus='left',plus='air'),dict(minus='right',plus='air')]
    return t,labels,specs


class Contact(unittest.TestCase):
    def test_closed_pec(self):
        for partial in (False,True):
            t,b,_ = adjacent(partial)
            for labels in (None,b):
                m = prepare_pec(t,labels)
                self.assertEqual(len(contacts(m)),0)
                self.assertEqual(len(orient(m)[1]),1)
                self.assertAlmostEqual(signed_volume(m.triangles),signed_volume(t),places=12)

    def test_volumes(self):
        for partial in (False,True):
            t,b,specs = adjacent(partial)
            m,joint,new = material_contacts(t,b,specs,None,None)
            self.assertTrue(joint)
            self.assertEqual(len(contacts(m)),0)
            for i,name in enumerate(['left','right']):
                sign = np.array([incidence_sign(x,name) for x in sides(new)])[m.block]
                skin = np.concatenate([m.triangles[sign<0],m.triangles[sign>0,::-1]])
                self.assertAlmostEqual(signed_volume(skin),signed_volume(t[b==i]),places=12)
            self.assertTrue(any('air' not in p for p in sides(new)))

    def test_finite_overlap(self):
        t,b,spec = adjacent()
        t[b==1, :, 0] -= .015
        with self.assertRaisesRegex(ValueError,"same volume"):
            material_contacts(t,b,spec,None,None)
        props = dict(left=dict(eps=2.5),right=dict(eps=2.5))
        plan = solve((t,b,('a','b')),[.6],[17.],materials=props,blocks=dict(zip(('a','b'),spec)),
                     options=dict(minimum=150),progress=None,plan=True)
        self.assertGreater(plan[0]['dof'],0)

    def test_against_shared(self):
        for medium in ('right','pec'):
            values = []
            for raw in (adjacent(),divided_box()):
                t,b,spec = raw
                if medium=='pec':
                    spec[1]['minus'] = 'pec'
                    if len(spec)==3:
                        spec[2]['plus'] = 'pec'
                names = ('a','b','internal')[:len(spec)]
                props = dict(left=dict(eps=2.5),right=dict(eps=1.6))
                result = solve((t,b,names),[.6],[0.,31.,67.],[0.,17.],materials=props,
                               blocks=dict(zip(names,spec)),options=dict(minimum=300),progress=None)
                values.append(result.field)
                self.assertLess(result.diagnostics[0]['interior']['max_field'],.25)
            self.assertLess(abs(values[0]-values[1]).max()/abs(values[1]).max(),.02)
