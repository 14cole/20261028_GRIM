"""Closed angular cuts for anisotropic volume currents and shifted scatterers."""
import unittest
import numpy as np
from fullwave.cuts import make,sample
from fullwave.files import frame
from fullwave import solve
from orchestration.checks.full_wave import bodies


class Cuts(unittest.TestCase):
    def test_surface(self):
        from .surface_angles import model
        # This also checks the world-frame reference phase after the
        # solver rotates a shifted, asymmetric target for meshing.
        for kind in ('asymmetric','box','loaded','magnetic','bistatic'):
            with self.subTest(kind=kind):
                mesh,az,el,extra = model(kind,204)
                args = dict(mesh=mesh,frequencies=[.43],azimuths=az,elevations=el,progress=None,**extra)
                opts = dict(minimum=95,quality='survey',algorithm='dense',threads=1)
                summary = solve(**args,options=opts,plan=True)[0]['angular_plan']
                tested = solve(**args,options=opts)
                direct = solve(**args,options=dict(opts,angular_interpolation=False))
                d = tested.diagnostics[0]
                self.assertFalse(d['angular']['fallback'])
                self.assertEqual(summary['estimated_looks'],d['independent_looks'])
                self.assertLess(d['independent_looks'],.72*direct.diagnostics[0]['independent_looks'])
                self.assertLess(d['estimated_bytes'],direct.diagnostics[0]['estimated_bytes'])
                np.testing.assert_allclose(tested.field,direct.field,rtol=1.e-9,atol=2.e-12)

    def test_surface_fallback(self):
        from unittest.mock import patch
        import fullwave.solver as solver
        mesh = bodies.box([-.09,-.08,-.04],[.09,.08,.04])
        args = dict(mesh=mesh,frequencies=[.38],azimuths=np.arange(360.),elevations=[24.],
                    progress=None)
        opts = dict(minimum=88,quality='survey',algorithm='dense',threads=1)
        direct = solve(**args,options=dict(opts,angular_interpolation=False))
        run = solver._run
        def corrupt(p,*args,**kwargs):
            value = run(p,*args,**kwargs)
            if p.cut is not None:
                value[-1,1] += 1.e-3
            return value
        with patch.object(solver,'_run',corrupt):
            retry = solve(**args,options=opts)
        detail = retry.diagnostics[0]
        self.assertTrue(detail['angular']['fallback'])
        self.assertEqual(detail['estimated_bytes'],direct.diagnostics[0]['estimated_bytes'])
        np.testing.assert_allclose(retry.field,direct.field,atol=1.e-13)
        for cfg in [dict(verify=True),dict(share=0.),dict(frequency_tolerance=.002)]:
            self.assertTrue(all('angular_plan' not in row for row in
                                solve(**args,options=dict(opts,**cfg),plan=True)))

    def test_unsampled_null(self):
        plan = make(np.arange(360.),[24.],np.array([[-.05]*3,[.05]*3]),11.,surface=True)
        index = next(i for i in (11,13,17) if i not in plan.hold)
        theta = np.deg2rad(index)
        def evaluate(d,e):
            return (d[:,1]*np.cos(theta)-d[:,0]*np.sin(theta))[:,None].astype(complex)
        values,record = sample(plan,evaluate,None)
        self.assertTrue(record['fallback'])
        self.assertIsNone(values)
        self.assertGreater(record['unchecked_nulls'],0)

    def test_band_guard(self):
        plan = make(np.arange(360.),[24.],np.array([[-.05]*3,[.05]*3]),11.,surface=True)
        def evaluate(d,e):
            f = np.ones((len(d),4),complex)
            f[-1,0] += 1.e-7
            return f
        vals,record = sample(plan,evaluate,None)
        self.assertFalse(record['fallback'])
        vals,record = sample(plan,evaluate,None,band_tolerance=.001)
        self.assertTrue(record['fallback'])
        self.assertIsNone(vals)
        self.assertGreater(record['relative_peak'],record['band_absolute_limit_over_peak'])

    def test_axes(self):
        origin = np.array([3.,-103.,2.])
        p = origin+np.array([[-.05,-.12,-.13],[.05,.12,.13]])
        k = 11.
        a = np.array([29.,33.,74.])
        rng = np.random.default_rng(8914)
        def evaluate(r,e):
            phase = np.exp(2j*k*(r@p[1]))
            mat = e@np.diag([1.3,.8j,3.1])@e.transpose(0,2,1)
            return phase[:,None]*mat.reshape(-1,4)
        for az,el in [(rng.uniform(-121.,181.,201),a),(a,rng.uniform(-90.,90.,211))]:
            plan = make(az,el,p,k)
            d,s = frame(np.repeat(az,len(el)),np.tile(el,len(az)))
            values,info = sample(plan,evaluate,None)
            self.assertFalse(info['fallback'])
            self.assertEqual(info['evaluated_looks'],plan.cost+info['direct_nulls'])
            self.assertLess(plan.cost,len(d)//2)
            np.testing.assert_allclose(values,evaluate(d,s),atol=1.e-11,rtol=1.e-11)
            with self.assertRaises(InterruptedError):
                sample(plan,evaluate,lambda:True)

    def test_undersampled(self):
        plan = make(np.arange(360.),[0.,30.],np.array([[-.04]*3,[.04]*3]),10.)
        def evaluate(r,pol):
            return np.exp(65j*np.arctan2(r[:,1],r[:,0]))[:,None]*np.array([[1,2,0,3]])
        got,info = sample(plan,evaluate,None)
        self.assertTrue(info['fallback'])
        self.assertEqual(info['evaluated_looks'],720+2*plan.count)
        np.testing.assert_allclose(got,evaluate(*plan.grid(plan.variable)),atol=1.e-14)

    def test_direct_nulls(self):
        plan = make(np.arange(360.),[0.,30.],np.array([[-.04]*3,[.04]*3]),10.)
        def evaluate(r,pol):
            return np.c_[r[:,0],r[:,1],np.ones(len(r)),np.zeros(len(r))].astype(complex)
        got,info = sample(plan,evaluate,None)
        self.assertFalse(info['fallback'])
        self.assertGreater(info['direct_nulls'],0)
        self.assertLessEqual(info['direct_nulls'],6)
        ids = [180,181,360,361,540,541]
        np.testing.assert_array_equal(got[ids],evaluate(*plan.grid(plan.variable))[ids])

    def test_volume(self):
        t = bodies.box([-.05]*3,[.05]*3)
        args = dict(mesh=t,frequencies=[.39],azimuths=[21.],
                    elevations=np.linspace(-90.,90.,93),
                    blocks={'*':dict(minus='m',plus='air')},
                    materials={'m':dict(eps={'diagonal':[1.45,1.7,2.]})},progress=None)
        opts = dict(volume_cells=4,threads=1)
        result = solve(**args,options=opts)
        self.assertFalse(result.diagnostics[0]['angular']['fallback'])
        direct = solve(**args,options=dict(opts,angular_interpolation=False))
        np.testing.assert_allclose(result.field,direct.field,rtol=1.e-5,atol=2.e-9)
        for partial,options in [(dict(transmitter=(15.,32.)),{}),({},dict(verify=True))]:
            plans = solve(**args,**partial,options=dict(opts,**options),plan=True)
            self.assertTrue(all('angular_plan' not in row for row in plans))
