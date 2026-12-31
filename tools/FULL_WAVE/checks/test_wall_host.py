"""A loaded support below a homogeneous shell and at a three-medium seam."""
import contextlib
import io
import unittest
import numpy as np

from fullwave import solve
from fullwave.regions import prepare_regions,sides,incidence_sign
from fullwave.screens import fluxes
from fullwave.topology import edge_index
from orchestration.checks.full_wave.bodies import box
from .wall_host import model,run


def divided_wall(right=75.-25j,film=None):
    # Two cuboids on one conducting slab. The common wall has an
    # impedance change on the same line as the vertical dielectric seam.
    parts,labels = [],[]
    def add(t,i):
        parts.append(t)
        labels.extend([i]*len(t))
    for i,x in enumerate([-.1,0.]):
        pec = box([x,-.05,-.04],[x+.1,.05,0.])
        block = box([x,-.05,0.],[x+.1,.05,.05])
        common = [1-i,7-i]
        add(np.delete(pec,common+[5,11],axis=0),0)
        add(pec[[5,11]],1+i)
        add(np.delete(block,common+[4,10],axis=0),3+i)
        if i==0:
            add(block[common],5)
    spec = [dict(minus='pec',plus='air'),dict(minus='pec',plus='a',impedance=80.+30j),
            dict(minus='pec',plus='b',impedance=right),dict(minus='a',plus='air'),
            dict(minus='b',plus='air'),dict(minus='a',plus='b')]
    if film is not None:
        spec[5]['sheet'] = film
    return np.concatenate(parts),np.array(labels),spec


class WallHost(unittest.TestCase):
    def test_sphere(self):
        with contextlib.redirect_stdout(io.StringIO()):
            result = run('ordinary',minimum=240,looks=3)
        self.assertIsNotNone(result)
        self.assertLess(result['worst_dB'],.5)
        self.assertLess(result['relative_complex_peak'],.08)

    def test_identical_host(self):
        for value in [83.+12j,dict(diagonal=[78.,103.,64.])]:
            shape,data = model(value,1.,1.)
            common = dict(frequencies=[.51],azimuths=[-3.,11.],options=dict(threads=1,minimum=125),
                          progress=None)
            x = solve(shape,**common,**data)
            y = solve(shape[0][shape[1]==1],**common,
                      blocks={'*':dict(minus='pec',plus='air',impedance=value)})
            np.testing.assert_allclose(x.field,y.field,rtol=1.e-10,atol=1.e-13)

    def test_continuity(self):
        for right in [75.-25j,0.]:
            for film in [None,45.]:
                t,b,spec = divided_wall(right,film)
                mesh,joint = prepare_regions(t,b,spec)
                self.assertTrue(joint)
                pairs = sides(spec)
                ej,d,m = fluxes(mesh,pairs,[s.get('sheet') for s in spec],None,
                                wall=[bool(s.get('impedance')) for s in spec])
                _,order,off = edge_index(mesh.faces)
                for medium in ('air','a','b'):
                    sign = np.repeat([incidence_sign(pairs[i],medium) for i in mesh.block],3)
                    for a in (sign[:,None]*ej.toarray()+(sign<0)[:,None]*d.toarray(),
                              sign[:,None]*m.toarray()):
                        np.testing.assert_array_equal(np.add.reduceat(a[order],off[:-1],axis=0),0.)
                found = False
                for a,z in zip(off[:-1],off[1:]):
                    rows = order[a:z]
                    tags = set(b[rows//3])
                    if tags=={1,2,5}:
                        found = True
                        self.assertEqual(bool(m[rows].nnz),bool(right))
                    if 0 in tags:
                        self.assertFalse(m[rows].nnz)
                self.assertTrue(found)

    def test_reciprocity(self):
        t,b,spec = divided_wall(dict(diagonal=[50.,80.,105.]),film=104.)
        names = tuple(map(str,range(len(spec))))
        mesh = t,b,names
        def calculate(tx,rx):
            out = solve(mesh,[.5],[rx[0]],[rx[1]],transmitter=tx,blocks=dict(zip(names,spec)),
                        materials=dict(a=dict(eps=1.7-.05j),b=dict(eps=2.4,mu=1.2)),
                        progress=None,options=dict(threads=1,minimum=130,algorithm='symmetric'))
            return out.field.ravel()
        x,y = (30.,42.),(106.,13.)
        a,b2 = calculate(x,y),calculate(y,x)
        self.assertGreater(abs(a[2:]).max(),1.e-4)
        self.assertLess(abs(a-b2[[0,1,3,2]]).max()/abs(a).max(),1.e-5)

    def test_impossible(self):
        shape,data = model(20.,1.8,1.)
        data['blocks']['sheet']['minus'] = 'air'
        with self.assertRaisesRegex(ValueError,'opaque impedance needs PEC'):
            solve(shape,[.5],[0.],plan=True,progress=None,**data)


if __name__=='__main__':
    unittest.main()
