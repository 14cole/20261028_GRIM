"""Reject data loss before any surface, volume or no-scatter shortcut."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from fullwave import solve,Options
from fullwave.__main__ import main
from fullwave.materials import value,read_table
from orchestration.checks.full_wave.bodies import box


class Input(unittest.TestCase):
    def test_switches(self):
        for key in ('align','symmetry','fit','gap_refine','verify','strict','cache_waves',
                    'smooth_rings','angular_interpolation','compress_rhs','volume_extrapolate',
                    'band_mesh','pack_scratch','fin_refine'):
            for v in ['false',0,1]:
                with self.subTest(key=key,v=v),self.assertRaisesRegex(ValueError,key):
                    Options(**{key:v}).settings()
        for key,v in [('threads',True),('minimum',30.5),('share',False),('spacing','0.2'),
                      ('grading',True),('weld_m',np.nan),('scratch_dir',True),('quality',{}),
                      ('rank_tolerance',[]),('volume_cells',True),('precision',None)]:
            with self.subTest(key=key,v=v),self.assertRaisesRegex(ValueError,key):
                Options(**{key:v}).settings()

    def test_labels(self):
        t = box([0.]*3,[.03]*3)
        names = ('body','tip')
        labels = np.zeros(len(t),int)
        def plan(mesh,**kw):
            return solve(mesh,[.31],[11.],plan=True,progress=None,
                         blocks={'*':dict(minus='air',plus='air')},**kw)
        d, = plan((t,labels,names))
        self.assertEqual(d['dof'],0)
        for v in [labels+.25,labels+2,labels-1,labels[:,None],labels[1:],
                  np.full(len(t),2**64-1,np.uint64)]:
            with self.subTest(labels=v),self.assertRaisesRegex(ValueError,'block'):
                plan((t,v,names))
        for v in ['ab',('same','same'),('a',1)]:
            with self.subTest(names=v),self.assertRaisesRegex(ValueError,'block'):
                plan((t,labels,v))
        for v in [t+1j,t.copy()[:,:,:2],t.copy()[:,:2,:],t+np.nan,t[:0]]:
            with self.subTest(shape=v.shape),self.assertRaises(ValueError):
                plan(v)
        with self.assertRaisesRegex(ValueError,'options'):
            plan(t,options=[])
        with self.assertRaisesRegex(ValueError,'names'):
            solve(t,[.3],[0.],blocks={'*':dict(minus=[],plus='air')},plan=True,progress=None)

    def test_axes(self):
        for f in [True,[False,1.],['2.1'],np.array([.31+.002j])]:
            with self.subTest(f=f),self.assertRaisesRegex(ValueError,'frequencies'):
                solve('absent.stl',f,[0.],plan=True,progress=None)

    def test_table_edges(self):
        with tempfile.TemporaryDirectory() as folder:
            table = Path(folder)/'edge.csv'
            labels = 'F_MHz,resistance_ohm,reactance_ohm\n'
            table.write_text(labels+'1001,3,-7\n1003,2,-6\n',encoding='utf8')
            z = read_table(table)
            self.assertEqual(z.at(1.001),(3.-7.j,))
            with self.assertRaisesRegex(ValueError,'outside'):
                z.at(np.nextafter(1.001,0.))
            table.write_text(labels+'1001,3,"-7\n',encoding='utf8')
            with self.assertRaisesRegex(ValueError,'Malformed'):
                read_table(table)
        for x in [['2','3'],[True,0.],np.bool_(True)]:
            with self.subTest(x=x),self.assertRaises(ValueError):
                value(x)
        self.assertEqual(value(np.array([1.,-2.])),1.-2.j)

    def test_bad_job_preserves_file(self):
        with tempfile.TemporaryDirectory() as folder:
            job = Path(folder)/'run.json'
            output = job.with_suffix('.grim')
            output.write_bytes(b'previous output')
            good = dict(mesh='absent.stl',units='m',frequencies=[.5],azimuths=[0.])
            for key,v,msg in [('options',{'verify':'false'},'verify'),('progress',False,'Unknown job key'),
                              ('elevations',{'start':False,'stop':3,'count':2},'start and stop')]:
                job.write_text(json.dumps(dict(good,**{key:v})),encoding='utf8')
                stderr = io.StringIO()
                with contextlib.redirect_stderr(stderr):
                    self.assertEqual(main([str(job)]),2)
                self.assertIn(msg,stderr.getvalue())
                self.assertNotIn('Traceback',stderr.getvalue())
                self.assertEqual(output.read_bytes(),b'previous output')
