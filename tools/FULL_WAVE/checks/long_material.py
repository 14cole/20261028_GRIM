"""Longer material sweep checks, including every omitted frequency."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from fullwave import solve
from fullwave.band_laws import inspect
from fullwave.frequency import bands
from .test_material_bands import BOX, BULK, WALL, OPTIONS, inputs


class MaterialSweeps(unittest.TestCase):
    def compare_direct(self,kwargs):
        result = solve(**kwargs,options=OPTIONS)
        json.dumps(result.diagnostics,allow_nan=False)
        skip = [i for i,d in enumerate(result.diagnostics) if d['algorithm']=='interpolated']
        self.assertGreater(len(skip),0)
        self.assertTrue(all(d['frequency_check']['accepted'] for d in result.diagnostics))
        self.assertTrue(all('direct_reason' not in d['frequency_policy'] for d in result.diagnostics))
        # At this frequency and minimum count, the area limit wins even
        # without a shared wavelength. Exercise the normal file reader too.
        sub = dict(kwargs,frequencies=kwargs['frequencies'][skip])
        control = solve(**sub,options=dict(OPTIONS,frequency_tolerance=None))
        np.testing.assert_allclose(result.field[:,:,skip],control.field,rtol=2.e-6,atol=2.e-12)
        return result

    def test_constant_laws(self):
        mat = {'d':dict(eps=[2.25,-.1],mu=[1.08,-.02])}
        layer = dict(WALL,layers=[dict(material='d',thickness_m=.002)])
        for law,m in [(dict(WALL,impedance=[120.,-31.]),None),
                      (dict(sheet=80.),None),(BULK,mat),(layer,mat)]:
            with self.subTest(law=law):
                self.compare_direct(inputs(law,m))

    def test_table_knots(self):
        f = np.linspace(.6,.64,65)
        f[32] = .62
        f = f[np.random.default_rng(597).permutation(len(f))]
        with TemporaryDirectory() as root:
            Path(root,'z.csv').write_text('Frequency_Hz,Resistance_Ohm,Reactance_Ohm\n'
                        '600000000,100,14\n620000000,105,11\n640000000,101,15\n')
            Path(root,'m.csv').write_text('FrequencyGHz,eps_real,eps_imag,mu_real,mu_imag\n'
                        '.6,2.4,-.12,1,0\n.62,2.5,-.11,1,0\n.64,2.36,-.12,1,0\n')
            for law,m in [(dict(WALL,impedance='z.csv'),None),(BULK,dict(d={'table':'m.csv'}))]:
                with self.subTest(law=law):
                    policy = inspect(f,{'*':law},m,root)
                    self.assertTrue(policy.active)
                    np.testing.assert_array_equal(policy.knots,[.62])
                    parts = list(bands(f,BOX,policy=policy))
                    self.assertEqual([len(q) for q,_ in parts],[33,32])
                    for ids,layout in parts:
                        self.assertIsNotNone(layout)
                        self.assertFalse(f[ids].min()<.62<f[ids].max())
                    out = self.compare_direct(inputs(law,m,f,root))
                    j = int(np.argmin(abs(f-.62)))
                    self.assertNotEqual(out.diagnostics[j]['algorithm'],'interpolated')
                    self.assertEqual(out.diagnostics[j]['frequency_policy']['internal_knots'],1)
                    with self.assertRaisesRegex(ValueError,'outside material'):
                        solve(**inputs(law,m,np.r_[f,.641],root),options=OPTIONS)
