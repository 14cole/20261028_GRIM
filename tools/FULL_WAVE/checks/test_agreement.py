"""Protect an existing output from a failed control comparison."""

import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from fullwave import Result
from fullwave.__main__ import main
from fullwave.review import review


class Acceptance(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        self.control = self.dir/'control.grim'
        self.out = self.dir/'output.grim'
        az,el,freq = np.arange(25.),np.array([12.]),np.array([1.,2.])
        self.result = Result(az,el,freq,np.ones((25,1,2,4),complex),[])
        self.f = self.result.field
        self.result.save(self.control)

    def rewrite(self,**change):
        with np.load(self.control,allow_pickle=False) as data:
            content = dict(data)
        with self.control.open('wb') as out:
            np.savez_compressed(out,**{**content,**change})

    def test_members_and_thresholds(self):
        self.f[5,0,0,0] *= 1.25
        self.f[9,0,1,0] *= 1.25j
        self.result.save(self.out,require_agreement=self.control)
        with np.load(self.out) as data:
            rows = json.loads(str(data['full_wave_agreement_json']))
        self.assertEqual([r['through_floor']['over_1dB'] for r in rows],[1,1])
        self.assertEqual(rows[1]['through_floor']['worst_dB']['azimuth_deg'],9.)
        prior = self.out.read_bytes()
        self.f[10,0,1,1] *= 1.3
        with self.assertRaisesRegex(ValueError,'2 GHz through_floor.*HH at az 10, el 12'):
            self.result.save(self.out,require_agreement=self.control)
        self.assertEqual(self.out.read_bytes(),prior)
        self.assertEqual(len(list(self.dir.iterdir())),2)

    def test_weak_and_zero(self):
        self.f[6,0,0,2] = 1.e-9
        self.f[:,:,1] = 0.
        self.result.save(self.control)
        self.result.require_agreement(self.control)
        self.f[6,0,0,2] *= -2.
        self.f[1,0,1,3] = 1.e-17
        with self.assertRaisesRegex(ValueError,r'1 GHz weak.*VH at az 6.*\+6\.0206.*2 GHz weak.*HV'):
            self.result.require_agreement(self.control)

    def test_orders_and_scores(self):
        self.f[:] = np.random.default_rng(323).normal(size=self.f.shape)
        self.f[12,0,1,3] = .001
        self.result.transmitter = (-52.,5.)
        self.result.save(self.control)
        self.rewrite(frequencies=self.result.frequencies[::-1],azimuths=self.result.azimuths[::-1],
                     polarizations=['HV','VH','HH','VV'],
                     rcs_complex=np.asfortranarray(self.f[::-1,:,::-1,::-1],dtype='>c8'))
        self.f[12,0,1,3] *= 1.18
        self.f[5,0,0,1] *= 1.07
        self.f[8,0,1,2] *= 1.05
        self.f[1,0,1,0] *= -1.
        with patch('fullwave.agreement.CHUNK',7):
            rows = self.result.require_agreement(self.control)
        self.result.save(self.out)
        check = review(self.out,self.control)
        for row,target in zip(rows,check['frequencies']):
            for name in ('GHz','peak_m','worst_absolute_error_m'):
                self.assertAlmostEqual(row[name],target[name])
            for band in ('through_floor','weak'):
                a,b = row[band],target[band]
                self.assertEqual(a['samples'],b['samples'])
                if a['samples']:
                    for name,value in a['worst_dB'].items():
                        if isinstance(value,str):
                            self.assertEqual(value,b['worst_dB'][name])
                        else:
                            self.assertAlmostEqual(value,b['worst_dB'][name])

    def test_protect_input_and_abort(self):
        with self.assertRaisesRegex(ValueError,"separate control"):
            self.result.save(self.control,require_agreement=self.control)
        self.result.transmitter = (0.,0.)
        with self.assertRaisesRegex(ValueError,'Different transmitter'):
            self.result.require_agreement(self.control)
        self.result.transmitter = None
        with patch('fullwave.agreement.CHUNK',4):
            with self.assertRaises(InterruptedError):
                self.result.save(self.out,iter([False]*450+[True]).__next__,require_agreement=self.control)
        self.assertFalse(self.out.exists())
        self.rewrite(rcs_complex=self.f*np.nan)
        with self.assertRaisesRegex(ValueError,"nonfinite"):
            self.result.require_agreement(self.control)
        self.rewrite(phase_reference="shifted")
        with self.assertRaisesRegex(ValueError,"phase"):
            self.result.require_agreement(self.control)

    def test_preflight(self):
        job = self.dir/'case.json'
        args = [str(job),'-o',str(self.out),'--require-agreement',str(self.control)]
        payload = dict(mesh="never-used.stl",azimuths=self.result.azimuths.tolist(),
                       frequencies=[1.,3.],elevations=[12.],units='m')
        with contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(io.StringIO()):
            with patch('fullwave.__main__.solve',return_value=self.result) as solve:
                job.write_text(json.dumps(payload))
                self.assertEqual(main(args+['--plan']),2)
                self.assertIn("same axis values",err.getvalue())
                solve.assert_not_called()
                job.write_text(json.dumps(dict(payload,frequencies=[1.,2.])))
                self.assertEqual(main(args),0)
                self.assertEqual(solve.call_count,1)
                self.assertTrue(self.out.exists())
