"""Diagnostic-only curvature checks, memory, cancellation and refusal contracts."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
import csv

import numpy as np

from fullwave import Options,solve
from fullwave import smooth
from fullwave.topology import index as smooth_index
from fullwave.review import review
from orchestration.checks.full_wave.bodies import box,ball_mesh
from .star_cases import AXES,TWIST
from .star_motion import geometry


class Curvature(TestCase):
    view = [11.,67.,135.,233.,295.,337.]
    tilt = [-8.,32.]
    basic = dict(threads=1,minimum=130,spacing=.21,angular_interpolation=False)

    def calculate(self,shape,load=0.,*,options=None,depth=2,**kwargs):
        scene,model,_ = geometry(shape,load,depth)
        settings = dict(self.basic,smooth_check=True)
        settings.update(options or {})
        return solve(scene,[1.27],self.view,self.tilt,**model,options=settings,progress=None,**kwargs)

    def test_fields(self):
        for load in [0.,87.+17j,(2.2-.17j,1.35-.06j)]:
            with self.subTest(load=load):
                plain = self.calculate(TWIST,load,options=dict(smooth_check=False))
                with self.assertRaisesRegex(ValueError,'smooth_check'):
                    plain.smooth_flags()
                out = self.calculate(TWIST,load)
                np.testing.assert_array_equal(plain.field,out.field)
                a,b = plain.diagnostics[0],out.diagnostics[0]
                d = b['smooth_check']
                self.assertEqual(b['estimated_bytes']-a['estimated_bytes'],d['workspace_bytes'])
                self.assertGreater(d['current_bytes'],0)
                self.assertGreater(d['maximum_change_m'],0.)
                self.assertEqual(d['combined_count'],int(out.smooth_flags().sum()))
                self.assertGreaterEqual(d['minimum_cosine'],.7)

    def test_review(self):
        with TemporaryDirectory() as path:
            root = Path(path)
            target,table = root/'smooth.grim',root/'flags.csv'
            opts = dict(verify=True,power_check='lossless')
            r = self.calculate(AXES,options=opts,resume_dir=root/'cache')
            r.save(target)
            again = self.calculate(AXES,options=opts,resume_dir=root/'cache')
            expected = r.smooth_flags()
            np.testing.assert_array_equal(expected,again.smooth_flags())
            self.assertTrue(expected.any())
            info, = review(target,csv_path=table,motion=True)['frequencies']
            self.assertEqual(info['smooth_count'],int(expected.sum()))
            self.assertEqual(info['smooth_count'],info['smooth_recorded'])
            with table.open() as f:
                rows = list(csv.DictReader(f))
            np.testing.assert_array_equal([int(x['smooth_any']) for x in rows],expected.ravel())
            self.assertEqual(sum(int(x['either_flag']) for x in rows),info['either_count'])
            self.assertTrue(all(x['smooth_coarse'] in ('0','1') for x in rows))
            r.diagnostics[0]['smooth_check']['flags_hex'] = ''
            with self.assertRaisesRegex(ValueError,'grid length'):
                r.smooth_flags()

    def test_plan(self):
        p, = self.calculate(TWIST,plan=True)
        self.assertIn('smooth_check',p)
        self.assertNotIn('flags_hex',p['smooth_check'])
        with self.assertRaisesRegex(ValueError,'[Bb]udget|memory'):
            self.calculate(TWIST,options=dict(memory_gb=.16))

    def test_walls(self):
        with self.assertRaisesRegex(ValueError,'crease|coarse'):
            solve(box([-.03]*3,[.03]*3),[1.],self.view,progress=None,
                  options=dict(self.basic,smooth_check=True))
        t = ball_mesh(.05,2)
        mesh = t,np.arange(len(t))%2,('left','right')
        blocks = {key:dict(minus='pec',plus='air',impedance=z)
                  for key,z in zip(('left','right'),(5.,10.))}
        scene = type('Scene',(),dict(coating=None,kind='opaque',boundaries=list(blocks.values()),
                                    mesh=smooth_index(t,mesh[1])))
        with self.assertRaisesRegex(ValueError,'impedance change'):
            smooth.screen(scene,[5.,10.],None)
        with self.assertRaisesRegex(ValueError,'monostatic'):
            self.calculate(TWIST,transmitter=(0.,0.))
        with self.assertRaisesRegex(ValueError,'smooth_check'):
            Options(smooth_check='yes').settings()

    def test_portable(self):
        from .test_standalone import child,unpack
        from orchestration.checks.full_wave.bodies import write_stl
        import json
        with TemporaryDirectory() as folder:
            root,_ = unpack(Path(folder))
            write_stl(root/'twist.stl',geometry(TWIST,0.,2)[0][0])
            job = dict(mesh='twist.stl',units='m',frequencies=[2.86],azimuths=self.view,
                       elevations=self.tilt,output='twist.grim',options=self.basic)
            (root/'job.json').write_text(json.dumps(job),encoding='utf8')
            p, = json.loads(child(root,'-m','fullwave','job.json','--plan','--smooth-check'))
            self.assertGreater(p['smooth_check']['workspace_bytes'],0)
            child(root,'-m','fullwave','job.json','--smooth-check')
            child(root,'-m','fullwave.review','twist.grim','--motion','--csv','flag.csv')
            with (root/'flag.csv').open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),4*len(self.tilt)*len(self.view))
            self.assertTrue(any(int(r['smooth_any']) for r in rows))
            self.assertTrue(all(int(r['either_flag'])>=int(r['smooth_any']) for r in rows))

    def test_cancel_patch(self):
        started = False
        build = smooth._patches
        def stop(*args):
            nonlocal started
            started = True
            return build(*args)
        with patch.object(smooth,'_patches',stop), self.assertRaises(InterruptedError):
            self.calculate(TWIST,cancel=lambda:started)
