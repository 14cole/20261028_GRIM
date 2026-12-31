"""Free resistive sheets sharing an exterior with a Leontovich conductor."""
from unittest import TestCase

import numpy as np
from fullwave import solve
from fullwave.boundary import orient_skin,skin_magnetic
from fullwave.topology import prepare_sheets,edge_index,signed_volume
from orchestration.checks.full_wave import bodies
from .flange import model
from .mixed_reference import sample


class MixedSurface(TestCase):
    def test_isolated_patches(self):
        from fullwave.assembly import fluxes
        from fullwave.boundary import opaque_maps
        from fullwave.topology import index
        t = bodies.box([-.1]*3,[.1]*3)
        m = index(np.vstack([t,t+1.]))
        z = np.r_[np.ones(len(t)+1),np.zeros(len(t)-1)]
        with self.assertRaisesRegex(ValueError,"isolated coating"):
            opaque_maps(fluxes(m)[0],z)
        with self.assertRaisesRegex(ValueError,"isolated coating"):
            skin_magnetic(m,z,np.zeros(len(z),bool))
        with self.assertRaisesRegex(ValueError,"isolated triangle"):
            fluxes(index(np.vstack([t,t[:1]+1.])))

    def test_independent(self):
        for perfect,patch in [(False,False),(True,True)]:
            result = sample(716,perfect,patch,order=5,show=False)
            self.assertLess(result['relative_complex_peak'],3.e-4)
            self.assertLess(result['worst_dB'],.02)

    def test_triple_line(self):
        body = bodies.box([-.1]*3,[.1]*3)
        fin = bodies.box([0.,-.06,.075],[.17,.045,.2])[[0,6]]
        sheet = np.array([False,True])
        tags = np.repeat([1,0],[len(fin),len(body)])
        mesh = prepare_sheets(np.vstack([fin,body]),tags,sheet,join=False)
        free = sheet[mesh.block]
        mesh.faces[~free] = mesh.faces[~free,::-1]
        orient_skin(mesh,sheet)
        self.assertGreater(signed_volume(mesh.triangles[~free]),0.)
        _,order,off = edge_index(mesh.faces)
        joined = np.flatnonzero(np.diff(off)==3)
        self.assertTrue(len(joined))
        for value in (0.,1.):
            z = np.where(free,value,.3+.04j)
            m = skin_magnetic(mesh,z,free)
            self.assertEqual(m[np.repeat(free,3)].nnz,0)
            for j in joined:
                part = m[order[off[j]:off[j+1]]]
                self.assertEqual(part.nnz,2 if value else 0)
                np.testing.assert_array_equal(part.sum(0),0.)

    def test_zero_skin_limit(self):
        # A frequency-independent zero skin must give the ordinary
        # attached sheet and the same check points.
        obj,blocks = model('sheet',0.,12)
        opts = dict(minimum=72,threads=1,algorithm='dense')
        def run():
            return solve(obj,[.4],[1.,33.],blocks=blocks,options=opts,progress=None)
        x = run()
        for key in ('0','1'):
            blocks[key]['impedance'] = [0.,0.]
        y = run()
        np.testing.assert_array_equal(x.field,y.field)
        self.assertEqual(x.diagnostics[0]['interior'],y.diagnostics[0]['interior'])

    def test_reciprocal_and_constraints(self):
        obj,blocks = model('both',0.,12)
        base = dict(minimum=78,threads=1,leaf_size=128,precision='double')
        def run(**overrides):
            return solve(obj,[.45],[18.,93.],[6.,37.],blocks=blocks,
                         options=dict(base,**overrides),progress=None)
        full = run(algorithm='dense')
        sym = run(algorithm='symmetric')
        self.assertLess(np.max(abs(full.field-sym.field)),1.e-4)
        self.assertLess(sym.diagnostics[0]['reciprocity_relative_peak'],1.e-9)
        fitted = run(algorithm='symmetric',chief_points=4)
        self.assertIn('chief',fitted.diagnostics[0])
        self.assertGreater(fitted.diagnostics[0]['interior']['samples'],0)
        self.assertTrue(np.all(np.isfinite(fitted.field)))
