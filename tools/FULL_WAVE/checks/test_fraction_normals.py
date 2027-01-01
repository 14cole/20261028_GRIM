"""Direction of a single clipped material in a Cartesian volume cell."""
import unittest

import numpy as np

from fullwave import solve,volume


def directions(f,cancel=None):
    active = np.argwhere(f>1.e-10)
    flat = np.ravel_multi_index(tuple(active.T),f.shape)
    n,lost = volume._fraction_normals(f,flat,active,cancel)
    a = np.zeros(f.shape+(3,))
    a[tuple(active.T)] = n
    return a,lost


class NormalDirection(unittest.TestCase):
    def test_padded(self):
        rng = np.random.default_rng(181)
        f = rng.uniform(size=(51,47,53))
        f[f<.18] = 0.
        f[f>.83] = 1.
        g,n = directions(f)
        grad = np.stack(np.gradient(-np.pad(f,1)),axis=-1)[1:-1,1:-1,1:-1]
        size = np.linalg.norm(grad,axis=-1)
        active = f>1.e-10
        visible = active & (size>1.e-7)
        grad[visible] /= size[visible,None]
        grad[~visible] = 0.
        np.testing.assert_allclose(g,grad,rtol=1.e-15,atol=0.)
        self.assertEqual(n,int((active & ~visible & (f<1.)).sum()))

    def test_edge_symmetry(self):
        rng = np.random.default_rng(161)
        x = rng.uniform(size=(3,5,7))
        a,n = directions(x)
        b,m = directions(x.transpose(1,2,0)[:,::-1])
        np.testing.assert_allclose(b,a.transpose(1,2,0,3)[:,::-1][...,[1,2,0]]*[1.,-1.,1.],atol=1.e-15)
        self.assertEqual(n,m)
        slab = np.ones((3,3,1))
        slab[1,1] = .63
        u,n = directions(slab)
        np.testing.assert_array_equal(u[1,1],0.)
        np.testing.assert_array_equal(u[:,:,:,2],0.)
        self.assertEqual(n,1)
        slab[0,1,0] -= 1.e-8
        self.assertEqual(directions(slab)[1],1)
        slab[0,1,0] -= 1.e-6
        self.assertEqual(directions(slab)[1],0)

    def test_cancel(self):
        calls = []
        def cancel():
            calls.append(True)
            return len(calls)==2
        with self.assertRaisesRegex(InterruptedError,'canceled'):
            directions(np.ones((42,42,42)),cancel)
        self.assertEqual(len(calls),2)


class InstalledNormals(unittest.TestCase):
    @staticmethod
    def example():
        from orchestration.checks.full_wave.bodies import box
        return dict(mesh=box([0.]*3,[.25,.18,.03]),frequencies=[.01],azimuths=[7.],
                    blocks={'*':dict(minus='m',plus='air')},
                    materials={'m':dict(eps=dict(diagonal=[2.,2.3,1.7]))},progress=None)

    def test_depth(self):
        for quality,target in [('survey',2),('standard',4),('fine',6)]:
            p = solve(**self.example(),options=dict(threads=1,quality=quality),plan=True)
            d = p[0]
            r = d['volume_resolution']
            self.assertEqual(r['interface_normal'],'fraction_gradient')
            self.assertEqual(r['depth_target'],target)
            self.assertGreaterEqual(d['mean_thickness_cells']['m'],target-1.e-12)
            self.assertLess(d['mean_thickness_cells']['m'],target+.1)
            self.assertEqual(r['base_cells'],d['shape'][0])
        p, = solve(**self.example(),options=dict(threads=1,volume_cells=24),plan=True)
        self.assertIsNone(p['volume_resolution']['depth_target'])
        self.assertEqual(p['shape'][0],24)

    def test_change_and_deferred(self):
        args = self.example()
        args['frequencies'] = [.01,.09]
        opts = dict(threads=1,volume_cells=24)
        p = solve(**args,options=opts,plan=True)
        rules = [d['volume_resolution']['interface_normal'] for d in p]
        self.assertEqual(rules,['fraction_gradient','nearest_facet'])
        for d in p:
            self.assertTrue(any('rule changes' in msg for msg in d['alerts']))
        args['materials']['m']['eps'] = lambda p,f: 2.
        u,v = solve(**args,options=opts,plan=True)
        self.assertEqual(u['volume_resolution']['interface_normal'],'nearest_facet')
        self.assertFalse(any('rule changes' in msg for msg in v['alerts']))

    def test_distinct_materials(self):
        from .test_regions import divided_box
        t,ids,spec = divided_box()
        names = ('a','b','cut')
        args = dict(mesh=(t,ids,names),frequencies=[.005],azimuths=[11.],
                    options=dict(threads=1,volume_cells=12),plan=True,progress=None,
                    blocks=dict(zip(names,spec)))
        rules = []
        for eps in (1.8,2.):
            d, = solve(**args,materials=dict(left={'eps':2.},right={'eps':eps}))
            rules.append(d['volume_resolution']['interface_normal'])
        self.assertEqual(rules,['nearest_facet','fraction_gradient'])

    def test_weak_bistatic(self):
        from .dual_series import setup,compare
        from .dual_orbits import reference
        args = setup('weak',.02,0)
        args['options'] = dict(threads=1,volume_cells=12)
        out = solve(**args)
        r = out.diagnostics[0]['volume_resolution']
        self.assertEqual(r['interface_normal'],'fraction_gradient')
        self.assertEqual(r['ambiguous_normals'],0)
        y = reference('weak',.02)
        s = compare(out.field.reshape(-1,4),y,False)
        self.assertEqual(s['looks']-s['above_floor'],36)
        self.assertLess(s['worst_dB'],.1)
        self.assertLess(s['weak_worst_dB'],1.)
