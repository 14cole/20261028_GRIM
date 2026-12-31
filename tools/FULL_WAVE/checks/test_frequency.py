"""Frequency interpolation is conditional on extra direct field solves."""
import json
import unittest

import numpy as np

from fullwave import solve
from fullwave.files import frame
from fullwave.frequency import schedule,nodes,mesh_plan
from fullwave.materials import C0
from orchestration.checks.full_wave.bodies import box


class Frequency(unittest.TestCase):
    def test_checked_phase(self):
        f = np.linspace(.71,.90,64)
        n = 7
        r = frame(np.arange(n)*25.,[18.])[0]
        tx = frame([36.],[43.])
        geometry = box([0.]*3,[.08]*3)+[203.,-40.,5.]
        center = (geometry.min((0,1))+geometry.max((0,1)))*.5
        for transmitter in [None,tx]:
            distance = (r+(r if transmitter is None else transmitter[0]))@center
            want = np.exp(1j*(2.e9*np.pi/C0)*f*distance[:,None])
            want = (want*(1.+2j*f+3*f**3))[:,None,:,None]*np.arange(4)
            for irregular in [False,True]:
                data = np.full_like(want,np.nan)
                records = [None]*len(f)
                order = np.random.default_rng(88).permutation(len(f)) if irregular else np.arange(len(f))
                done = []
                for j in schedule(f[order],data,records,geometry,r,transmitter,1.e-6,None,None):
                    data[:,:,j] = want[:,:,order[j]]
                    records[j] = dict(alerts=[],dof=250)
                    done.append(j)
                self.assertLess(len(done),len(f)//2)
                self.assertTrue(all(rec['frequency_check']['accepted'] for rec in records))
                np.testing.assert_allclose(data,want[:,:,order],atol=2.e-10,rtol=2.e-10)

    def test_fallback(self):
        f = np.linspace(.71,.88,64)
        r = frame([0.],[0.])[0]
        geometry = box([-.05]*3,[.05]*3)
        from fullwave.refinement import THIN_WALL
        for case in ['spike','mesh','same-size change','alert','wall change','wall plus alert']:
            data = np.full((1,1,len(f),4),np.nan,complex)
            records = [None]*len(f)
            spike = nodes(f)[1][2]
            seen = []
            for j in schedule(f,data,records,geometry,r,None,1.e-4,None,None):
                data[:,:,j] = 1.+int(j==spike and case=='spike')
                records[j] = dict(mesh_reused=not (j==spike and case=='same-size change'),
                                  alerts=['suspect'] if j==spike and case=='alert' else [],
                                  dof=301 if j==spike and case=='mesh' else 300)
                if case.startswith('wall'):
                    records[j].update(alerts=[THIN_WALL],thin_wall_check=dict(lines=4))
                    if j==spike:
                        if case=='wall change':
                            records[j]['thin_wall_check']['lines'] = 5
                        else:
                            records[j]['alerts'].append('current residual')
                seen.append(j)
            self.assertEqual(sorted(seen),list(range(len(f))))
            self.assertTrue(all(not rec['frequency_check']['accepted'] for rec in records))

    def test_public(self):
        t = box([-.02,-.03,-.02],[.02,.03,.02])+[.3,-.17,.15]
        f = np.linspace(.6,.665,31)[::-1]
        opts = dict(minimum=26,threads=1,interior_points=0,symmetry=False)
        args = dict(mesh=t,frequencies=f,azimuths=[11.,86.],elevations=[-3.,18.],
                    progress=None,transmitter=(52.,-40.))
        z = solve(**args,options=dict(opts,frequency_tolerance=1.e-4))
        ids = [i for i,d in enumerate(z.diagnostics) if d['algorithm']=='interpolated']
        self.assertTrue(ids)
        self.assertTrue(all(any('coarser than survey' in msg for msg in d['alerts'])
                            for d in z.diagnostics))
        np.testing.assert_array_equal([d['ghz'] for d in z.diagnostics],f)
        json.dumps(z.diagnostics,allow_nan=False)
        args['frequencies'] = f[ids]
        direct = solve(**args,options=opts)
        np.testing.assert_allclose(z.field[:,:,ids],direct.field,rtol=1.e-6,atol=1.e-12)
        opts['frequency_tolerance'] = .01
        with self.assertRaisesRegex(ValueError,'spatial surface'):
            solve(**args,blocks={'*':dict(sheet=lambda x:120.)},options=opts)
        with self.assertRaisesRegex(ValueError,'verify'):
            solve(**args,options=dict(opts,strict=True))

    def test_mesh_reuse(self):
        t = box([-.023,-.025,-.02],[.023,.025,.02])
        opts = dict(threads=1,minimum=60,interior_points=3,verify=True)
        kwargs = dict(mesh=t,azimuths=[0.,23.],options=opts,progress=None)
        for model in [{},dict(blocks={'*':dict(minus='resin',plus='air')},
                             materials={'resin':dict(eps=[2.1,-.08])})]:
            out = solve(frequencies=[.29,.32],**kwargs,**model)
            once = solve(frequencies=[.32],**kwargs,**model)
            np.testing.assert_allclose(out.field[:,:,1],once.field[:,:,0],atol=1.e-13)
            a,b = out.diagnostics
            self.assertFalse(a['mesh_reused'])
            self.assertTrue(b['mesh_reused'] and b['coarser']['mesh_reused'])
            self.assertIsNot(a['notes'],b['notes'])
            self.assertNotEqual(b['target_m'],b['coarser']['target_m'])
        plan = solve(frequencies=[.3,5.],plan=True,**kwargs)
        self.assertFalse(any(p['mesh_reused'] for p in plan))

    def test_band_mesh(self):
        t = box([0.,0.,0.],[.13,.036,.042])
        a = np.linspace(1.03,1.15,32)
        b = np.linspace(3.1,3.22,36)
        order = np.random.default_rng(826).permutation(len(a)+len(b)+1)
        f = np.r_[a,b,6.][order]
        target = np.r_[np.full_like(a,a[-1]),np.full_like(b,b[-1]),6.]
        sized,eligible = mesh_plan(f,t)
        np.testing.assert_array_equal(sized,target[order])
        np.testing.assert_array_equal(eligible,f!=6.)
        args = dict(mesh=t,frequencies=a[::-1],azimuths=[18.,37.],elevations=[8.],
                    progress=None,transmitter=(12.,-18.))
        opts = dict(threads=1,quality='survey',minimum=20,interior_points=0)
        z = solve(**args,options=dict(opts,frequency_tolerance=.002))
        direct = solve(**args,options=dict(opts,band_mesh=True))
        self.assertTrue(all(d['mesh_ghz']==a[-1] for d in direct.diagnostics))
        self.assertEqual(sum(d['mesh_reused'] for d in direct.diagnostics),len(a)-1)
        self.assertTrue(any(d['algorithm']=='interpolated' for d in z.diagnostics))
        self.assertTrue(all(any('coarse ungraded crease' in m for m in d['alerts'])
                            for d in z.diagnostics))
        for record in z.diagnostics:
            self.assertEqual(record['thin_wall_check'],direct.diagnostics[0]['thin_wall_check'])
        np.testing.assert_allclose(z.field,direct.field,rtol=.002,atol=1.e-9)
        local = solve(**args,options=dict(opts,band_mesh=False),plan=True)
        self.assertGreater(local[-1]['target_m'],direct.diagnostics[-1]['target_m'])
        limits = solve(**args,options=dict(opts,frequency_tolerance=.002),plan=True)
        self.assertEqual({d['target_m'] for d in limits},{local[0]['target_m']})
        for mode in [1,'false']:
            with self.assertRaisesRegex(ValueError,'band_mesh'):
                solve(**args,options=dict(opts,band_mesh=mode))
        with self.assertRaisesRegex(ValueError,'volume media'):
            solve(**args,options=dict(opts,band_mesh=True,volume_cells=8))

    def test_checked_angles_inside_a_band(self):
        t = box([-.019,-.025,-.021],[.019,.025,.021])+[.63,-.07,.12]
        args = dict(mesh=t,frequencies=np.linspace(.57,.64,31),
                    azimuths=np.arange(0.,360.,2.),elevations=[13.],progress=None,
                    transmitter=(39.,-18.))
        opts = dict(threads=1,minimum=28,symmetry=False,interior_points=0)
        trial = solve(**args,options=dict(opts,frequency_tolerance=.0005))
        records = [d for d in trial.diagnostics if d['algorithm']!='interpolated']
        self.assertLess(len(records),31)
        for row in records:
            self.assertTrue(row['frequency_check']['accepted'])
            self.assertFalse(row['angular']['fallback'])
            self.assertLess(row['angular']['relative_peak'],row['angular']['band_absolute_limit_over_peak'])
        control = solve(**args,options=dict(opts,angular_interpolation=False,band_mesh=True))
        np.testing.assert_allclose(trial.field,control.field,rtol=1.e-6,atol=1.e-12)

    def test_table_can_remove_a_boundary(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as folder:
            Path(folder,'media.csv').write_text(
                'FrequencyGHz,eps_real,eps_imag,mu_real,mu_imag\n'
                '.4,2,-.05,1,0\n.5,1,0,1,0\n.6,3,-.2,1,0\n')
            out = solve(box([0.]*3,[.05]*3),[.4,.5,.6],[10.],root=folder,
                        blocks={'*':dict(minus='a',plus='air')},
                        materials={'a':{'table':'media.csv'}},
                        options=dict(minimum=44,threads=1),progress=None)
            self.assertFalse(out.diagnostics[2]['mesh_reused'])
            self.assertEqual(out.diagnostics[1]['dof'],0)
            self.assertEqual(abs(out.field[:,:,1]).max(),0.)
            self.assertGreater(abs(out.field[:,:,2]).max(),0.)


if __name__=='__main__':
    unittest.main()
