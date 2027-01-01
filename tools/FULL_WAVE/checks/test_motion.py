"""The sensitivity mask is per sample and independent of the comparison control."""
import csv
import io
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from fullwave import Result,solve
from fullwave.refinement import motion_values,motion_phase,record_motion,WEAK
from fullwave.review import main,review
from orchestration.checks.full_wave.bodies import box


class Sensitivity(unittest.TestCase):
    def test_sparse_window_and_origin(self):
        az = np.array([1.,14.,180.,-1.,358.])
        el = np.array([-10.,2.,-20.])
        rng = np.random.default_rng(9)
        x = np.exp(rng.normal(size=(len(az),len(el),4)))
        info = dict(geometry_change=dict(max_rad=.036),rings=dict(mesh_phase_rad=.080))
        self.assertEqual(motion_phase(info),.08)
        self.assertEqual(motion_phase(dict(geometry_change=dict(max_rad=.8))),1.)
        for mono in [True,False]:
            kR = 20.
            radius = 360./((2. if mono else 1.)*(1.+kR))
            expected = np.empty(x.shape)
            for i,a in enumerate(az):
                for j,e in enumerate(el):
                    left = x[abs((az-a+180.)%360.-180.)<=radius,j,:]
                    right = x[i,abs(el-e)<=radius,:]
                    expected[i,j] = np.maximum(left.max(axis=0),right.max(axis=0))
            intended = .08*(expected-x)
            self.assertTrue((intended>WEAK*x).any())
            for wave in [x,x*np.exp(1j*rng.normal(size=x.shape))]:
                flags,error = motion_values(wave,info,(az,el),kR,mono)
                np.testing.assert_allclose(error,intended,atol=2.e-15)
                np.testing.assert_array_equal(flags,intended>WEAK*x)
        with self.assertRaises(InterruptedError):
            motion_values(x,info,(az,el),5.,True,lambda: True)
        with self.assertRaises(ValueError):
            motion_phase(dict(geometry_change=dict(max_rad=float('inf'))))

    def test_numerical_null(self):
        x = np.ones((2,4),complex)
        x[0] = [0.,9.99e-5,1.e-4,.03]
        info = dict(geometry_change=dict(max_rad=.025))
        active,proxy = motion_values(x,info,([0.,.25],[0.]),20.,True)
        np.testing.assert_array_equal(active[0],[False,False,True,True])
        self.assertAlmostEqual(proxy[0,0],.05)
        nothing,delta = motion_values(x,{},([0.,.25],[0.]),20.,True)
        self.assertFalse(nothing.any() or delta.any())

    def test_recover_both_grids(self):
        a,e,g = np.array([1.,-2.,130.]),np.array([19.]),np.array([.9])
        f = np.ones((3,4),complex)
        c = f.copy()
        f[1,0] = .021
        c[0,1] = .032
        coarse = dict(geometry_change=dict(max_rad=.018))
        info = dict(alerts=[],ghz=g[0],geometry_change=dict(max_rad=.017),coarser=coarse,
                    extrapolation_scale=.4)
        record_motion(f,c,info,(a,e),3.,True)
        stats = info['geometry_sensitivity']
        self.assertEqual(stats['count'],2)
        self.assertEqual(stats['coarse']['largest']['channel'],'HH')
        self.assertEqual(stats['final']['largest']['azimuth_deg'],-2.)
        self.assertIn('sensitivity',info['alerts'][0])
        field = (f+.4*(f-c))[:,None,None]
        r = Result(a,e,g,field,[info],change_db=np.zeros(field.shape),change_field=(f-c)[:,None,None])
        with TemporaryDirectory() as folder:
            file = Path(folder)/'test.grim'
            output = file.with_suffix('.csv')
            r.save(file)
            rec, = review(file,motion=True,csv_path=output)['frequencies']
            self.assertEqual((rec['count'],rec['coarse_count'],rec['final_count']),(2,1,1))
            with output.open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows),12)
            self.assertEqual([i for i,d in enumerate(rows) if d['motion_flag']=='1'],[1,4])
            self.assertAlmostEqual(float(rows[4]['final_m']),.021)
            with self.assertRaisesRegex(ValueError,'alone'):
                review(file,file,motion=True)
            with self.assertRaisesRegex(ValueError,'separate'):
                review(file,csv_path=file,motion=True)

    def test_direct_file(self):
        mesh = box([-.05]*3,[.05]*3)
        r = solve(mesh,[.6],[-9.,0.,21.],options=dict(threads=1,minimum=50),progress=None)
        self.assertIn('geometry_sensitivity',r.diagnostics[0])
        with TemporaryDirectory() as folder:
            file = Path(folder)/'test.grim'
            r.save(file)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(file),'--motion']),0)
            entry, = review(file,motion=True)['frequencies']
            self.assertEqual(entry['count'],entry['recorded_count'])
            self.assertIsNone(entry['coarse_count'])
            r.diagnostics[0].pop('geometry_sensitivity')
            r.save(file)
            with self.assertRaisesRegex(ValueError,'No geometry sensitivity'):
                review(file,motion=True)
