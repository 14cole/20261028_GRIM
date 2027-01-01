"""Recover and compare per-sample coherent fields even at weak returns."""
import contextlib
import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from fullwave import Result, solve
from fullwave.refinement import compare, compare_samples, phase, compare_surfaces, surface_resolution
from fullwave.review import main, review
from orchestration.checks.full_wave.bodies import box


class Coherence(unittest.TestCase):
    def test_directions_in_grid_check(self):
        axes = np.array([90.,-5.,8.]),np.array([22.,-20.])
        fine = np.zeros((3,2,4),complex)
        fine[0,0,0] = 1.
        fine[2,0,1] = .7
        fine[2,1,2] = .004
        fine[0,1,3] = 5.e-6
        fine[1,1,1] = -.6
        coarse = fine.copy()
        coarse[2,0,1] *= 2.
        coarse[2,1,2] /= 2.
        coarse[0,1,3] = 0.
        coarse[1,1,1] *= -1.
        messages = []
        info = dict(ghz=1.8,alerts=[])
        compare(fine.reshape(-1,4),coarse.reshape(-1,4),info,axes=axes,progress=messages.append)
        samples = info['check_worst']
        self.assertEqual(set(samples),{'main','weak','deep','phase'})
        self.assertEqual(len(messages),4)
        self.assertIn('HH at az 8, el 22',messages[0])
        self.assertAlmostEqual(samples['main']['signed_dB'],-20*np.log10(2))
        self.assertIn('VH at az 8, el -20',messages[1])
        self.assertAlmostEqual(samples['weak']['signed_dB'],20*np.log10(2))
        self.assertIn('HV at az 90, el -20',messages[2])
        self.assertIsNone(samples['deep']['phase_deg'])
        self.assertIn('HH at az -5, el -20',messages[3])
        self.assertAlmostEqual(samples['phase']['absolute_error_m'],1.2)
        self.assertAlmostEqual(abs(samples['phase']['phase_deg']),180.)
        json.dumps(info,allow_nan=False)
        # Printing examples does not change which comparisons fail.
        old = dict(ghz=1.8,alerts=[])
        compare(fine.reshape(-1,4),coarse.reshape(-1,4),old)
        self.assertEqual({k:v for k,v in info.items() if k!='check_worst'},old)
        with self.assertRaisesRegex(ValueError,'four channels'):
            compare(fine,coarse,info,axes=(axes[0],axes[1][:1]))

    def test_panel_scale(self):
        from fullwave.topology import index
        # Two right triangles with hypotenuses sqrt(2) and sqrt(8).
        t = np.array([[[0.,0.,0.],[1.,0.,0.],[0.,1.,0.]],
                      [[0.,0.,1.],[2.,0.,1.],[0.,2.,1.]]])
        a = surface_resolution(index(t))
        self.assertEqual(a['panels'],2)
        self.assertAlmostEqual(a['area_m2'],2.5)
        self.assertAlmostEqual(a['rms_longest_m'],np.sqrt((2.+4.*8.)/5.))
        self.assertEqual(a,surface_resolution(index(t.copy())))
        with self.assertRaises(InterruptedError):
            surface_resolution(index(t),lambda:True)
        b = surface_resolution(index(np.concatenate((t,t+np.array([0.,0.,2.])))))
        def alert(data,length=.8,dof=12):
            first = dict(surface_resolution=a,dof=6,target_m=1.)
            second = dict(surface_resolution=data,dof=dof,target_m=length,alerts=[])
            compare_surfaces(first,second)
            return ' '.join(second['alerts'])
        self.assertIn('same surface mesh',alert(a))
        self.assertIn('bulk edge',alert(b,length=1.))
        self.assertIn('area-weighted',alert(b))
        self.assertIn('surface panels',alert(dict(b,panels=2)))
        self.assertIn('current count',alert(b,dof=6))
        self.assertFalse(alert(dict(b,rms_longest_m=1.)))

    def test_spacing_floor(self):
        from orchestration.checks.full_wave.bodies import ball_mesh
        args = dict(mesh=ball_mesh(.016,2),frequencies=[1.],azimuths=[5.],progress=None,
                    options=dict(quality='fine',minimum=20,spacing=.01,threads=1,verify=True))
        a,b = solve(**args,plan=True)
        self.assertIn('surface_resolution',a)
        self.assertEqual(b['mesh_comparison']['target_ratio'],1.)
        self.assertTrue(any('Verification did not' in v or 'same surface mesh' in v
                            for v in b['alerts']))

    def test_silent_phase_change(self):
        # A sign reversal near a null passes magnitude and global peak checks.
        a = np.array([[1.,.012,.001,1.e-7]],complex)
        b = a*np.array([1.,-1.,1j,-1.])
        d = dict(alerts=[])
        z = np.empty_like(a)
        np.testing.assert_array_equal(compare(a,b,d,out=z),0.)
        np.testing.assert_array_equal(z,a-b)
        self.assertEqual(d['check_over_1db_count'],0)
        self.assertLess(d['check_complex_peak'],.05)
        self.assertEqual(d['check_phase_extra'],[[0,1],[0,2]])
        self.assertEqual(d['check_complex_weak_count'],2)
        self.assertTrue(any('phase' in x for x in d['alerts']))
        np.testing.assert_allclose(abs(phase(a,b,1.)),[[0.,180.,90.,180.]])
        angle = np.deg2rad(179.)
        self.assertAlmostEqual(float(phase(np.exp(1j*angle),np.exp(-1j*angle),1.)),-2.)

    def test_no_refinement(self):
        sample = np.ones((3,4),complex)
        info = dict(target_m=.01,dof=125,coarser=dict(dof=125),alerts=[])
        compare(sample,sample,info)
        self.assertTrue(any('current count' in x for x in info['alerts']))
        for a,b in [(sample*0,sample),(sample,sample*0)]:
            d = dict(alerts=[])
            self.assertTrue(np.isfinite(compare(a,b,d)).all())
            self.assertTrue(any('null' in x for x in d['alerts']))
        self.assertFalse(compare_samples(sample,sample*0,reference=True).main.any())
        self.assertTrue(np.isnan(phase(sample,sample*0,1.)).all())

    def test_surface(self):
        t = box([-.1]*3,[.1]*3)
        kw = dict(mesh=t,frequencies=[.5,.68],azimuths=[11.,45.],
                  elevations=[-8.,22.],progress=None)
        opts = dict(minimum=120)
        messages = []
        coarse = solve(**dict(kw,progress=messages.append),options=opts)
        self.assertEqual(sum('Discretization error is unknown' in s for s in messages),1)
        r = solve(**kw,options=dict(**opts,verify=True))
        fine,earlier = r.comparison()
        np.testing.assert_array_equal(fine,r.field)
        np.testing.assert_allclose(earlier,coarse.field,rtol=1.e-10,atol=1.e-13)
        self.assertIsNone(coarse.change_field)
        with self.assertRaisesRegex(ValueError,'verify'):
            coarse.comparison()
        for i,d in enumerate(r.diagnostics):
            self.assertIn('main',d['check_worst'])
            self.assertLess(d['mesh_comparison']['target_ratio'],1.)
            self.assertIn('surface_resolution',d['coarser'])
            self.assertEqual(d['check_main_samples']+d['check_weak_samples'],16)
            np.testing.assert_allclose(r.change_db[:,:,i],compare_samples(fine[:,:,i],earlier[:,:,i]).db,
                                       atol=1.e-5,rtol=2.e-6)

    def test_local_change_archive(self):
        axes = [np.array(x) for x in ([0.,359.,180.],[0.],[.7])]
        fine = np.zeros((3,1,1,4),complex)
        fine[:,0,0,:2] = [[.005,.005],[1.,1.],[.005,.005]]
        coarse = fine.copy()
        coarse[1,0,0,0] += .004j
        coarse[2,0,0,1] /= 2.
        info = dict(ghz=.7,alerts=[])
        db = compare(fine,coarse,info,axes=axes[:2],electrical_radius=10.)
        d = info['check_angular']
        self.assertEqual((d['extra_count'],d['point_count'],d['extra_weak_count']),(1,1,1))
        self.assertEqual(d['largest']['channel'],'VV')
        self.assertEqual(d['largest']['azimuth_deg'],0.)
        self.assertTrue(any('nearby angles' in s for s in info['alerts']))
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'uneven.grim'
            audit = path.with_suffix('.csv')
            Result(*axes,fine,[info],change_db=db,change_field=fine-coarse).save(path)
            out = review(path,csv_path=audit)
            row, = out['frequencies']
            self.assertEqual(row['check_angular']['extra_count'],1)
            with audit.open(encoding='utf8') as source:
                data = list(csv.DictReader(source))
            self.assertEqual([i for i,r in enumerate(data) if r['angular_extra']=='1'],[0])
            self.assertEqual([i for i,r in enumerate(data) if r['point_flag']=='1'],[9])
            self.assertAlmostEqual(float(data[0]['local_change_m']),.004)
            review(path,path,csv_path=audit)
            with audit.open(encoding='utf8') as source:
                self.assertTrue(all(r['local_change_m']=='' for r in csv.DictReader(source)))

    def test_angular_length_scale(self):
        t = box([-.1]*3,[.1]*3)
        from fullwave.materials import C0
        for tx in [None,(35.,-8.)]:
            out = solve(t,[.5],[0.,2.,180.],transmitter=tx,progress=None,
                        options=dict(minimum=120,verify=True))
            result, = out.diagnostics
            d = result['check_angular']
            expected = np.sqrt(3.)*.1*np.pi*1.e9/C0
            self.assertAlmostEqual(d['electrical_radius'],expected)
            self.assertEqual(d['monostatic'],tx is None)
            self.assertAlmostEqual(d['window_deg'],np.degrees((.5 if tx is None else 1.)/(1+expected)))

    def test_volume(self):
        kw = dict(mesh=box([-.1]*3,[.1]*3),frequencies=[.4],azimuths=[45.,90.],
                  blocks={'*':dict(minus='a',plus='air')},materials={'a':dict(eps=1.4)},progress=None)
        r = solve(**kw,options=dict(volume_cells=6,volume_extrapolate=True))
        self.assertIn('main',r.diagnostics[0]['check_worst'])
        self.assertGreater(r.diagnostics[0]['extrapolation_scale'],0.)
        fine,earlier = r.comparison()
        for n,x in [(6,earlier),(10,fine)]:
            single = solve(**kw,options=dict(volume_cells=n,volume_extrapolate=False))
            np.testing.assert_allclose(single.field,x,rtol=1.e-10,atol=1.e-13)

    def test_correction_only(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'data.grim'
            csv_path = path.with_suffix('.csv')
            fine = np.ones((1,1,2,4),complex)
            fine[0,0,0,2] = .001j
            delta = np.ones(fine.shape,complex)*.15j
            final = fine.copy()
            final[:,:,0] += delta[:,:,0]*2.
            info = [dict(ghz=1.,alerts=[],coarser=dict(ghz=1.,alerts=['test']),
                         extrapolation_scale=2.),dict(ghz=2.,alerts=[])]
            answer = Result(np.array([33.]),np.array([5.]),np.array([1.,2.]),final,
                            info,change_db=np.zeros(fine.shape),change_field=delta)
            answer.save(path)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([str(path),'--correction','--csv',str(csv_path)]),0)
            data = json.loads(out.getvalue())
            self.assertEqual(data['coarser_alerts'][0]['alerts'],['test'])
            a,b = data['frequencies']
            self.assertEqual(a['weak']['over_3dB'],1)
            self.assertEqual(a['weak']['worst_dB']['channel'],'VH')
            self.assertEqual(a['extrapolation_scale'],2.)
            self.assertEqual(b['extrapolation_scale'],0.)
            self.assertEqual(b['worst_absolute_error_m'],0.)
            with csv_path.open(encoding='utf8') as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows),8)
            self.assertAlmostEqual(float(rows[0]['returned_imag_m']),.3)
            self.assertAlmostEqual(float(rows[0]['fine_imag_m']),0.)
            self.assertAlmostEqual(float(rows[0]['phase_deg']),np.degrees(np.arctan(.3)))
            for extra in [dict(reference=path),dict(motion=True)]:
                with self.assertRaisesRegex(ValueError,'correction alone'):
                    review(path,correction=True,**extra)
            del info[0]['extrapolation_scale']
            answer.save(path)
            with self.assertRaisesRegex(ValueError,'No extrapolation'):
                review(path,correction=True)

    def test_inherited_warnings(self):
        from fullwave.refinement import inherit_alerts
        d = dict(alerts=['a'],coarser=dict(alerts=['a','b','b']))
        inherit_alerts(d)
        self.assertEqual(d['alerts'],['a'])
        d['extrapolation_scale'] = 1.
        inherit_alerts(d)
        inherit_alerts(d)
        self.assertEqual(d['alerts'],['a','Coarse grid used for extrapolation. b'])

    def test_archive_and_csv(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            f,ref,spread = [base/name for name in ('model.grim','control.grim','errors.csv')]
            axes = [np.array(x) for x in ([12.,-3.],[33.],[1.,2.])]
            z = np.arange(16).reshape(2,1,2,4)*(1.+1j)
            a = z.copy()
            a[1,0,1,3] *= 1j
            d = [dict(ghz=g,alerts=[]) for g in axes[2]]
            r = Result(*axes,a,d,change_db=np.zeros(z.shape),change_field=a-z)
            r.save(f)
            c = Result(axes[0][::-1],axes[1],axes[2][::-1],z[::-1,:,::-1],d[::-1])
            c.save(ref)
            with np.load(f,allow_pickle=False) as file:
                np.testing.assert_array_equal(file['full_wave_change_complex'],a-z)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([str(f),'--csv',str(spread)]),0)
            summary = json.loads(out.getvalue())
            self.assertEqual(summary['frequencies'][0]['weak']['undefined_phase'],1)
            last = summary['frequencies'][1]['through_floor']
            self.assertEqual(last['complex_flags'],1)
            self.assertEqual(last['over_1dB'],0)
            self.assertEqual(last['worst_complex']['channel'],'HV')
            self.assertAlmostEqual(last['worst_complex']['phase_deg'],90.)
            with spread.open(encoding='utf8') as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows),16)
            self.assertEqual(rows[0]['phase_deg'],'')
            self.assertAlmostEqual(float(rows[-1]['phase_deg']),90.)
            self.assertEqual(review(f,ref)['frequencies'],summary['frequencies'])
            with self.assertRaisesRegex(ValueError,'verify'):
                review(ref)
            with self.assertRaisesRegex(ValueError,'separate'):
                review(f,ref,f)
            old = spread.read_bytes()
            with patch('fullwave.review.evaluate',side_effect=KeyboardInterrupt):
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(main([str(f),'--csv',str(spread)]),130)
            self.assertEqual(old,spread.read_bytes())
            self.assertEqual(set(base.iterdir()),{f,ref,spread})
            c.transmitter = (10.,4.)
            c.save(ref)
            with self.assertRaisesRegex(ValueError,'transmitter'):
                review(f,ref)
            c.transmitter = None
            c.elevations = np.array([28.])
            c.save(ref)
            with self.assertRaisesRegex(ValueError,'axis'):
                review(f,ref)


if __name__=='__main__':
    unittest.main()
