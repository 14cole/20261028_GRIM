"""Control both free-space and material wavelengths on the volume grid."""
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from fullwave import solve
from fullwave.materials import C0
from .test_volume import CUBE,SIDE


class Wavelength(TestCase):
    def plan(self,eps,mu=1.,**options):
        return solve(CUBE,[1.],[0.],blocks=SIDE,materials={'m':dict(eps=eps,mu=mu)},
                     plan=True,progress=None,options=dict(threads=1,**options))

    def test_tensor(self):
        law = dict(tensor=[[3.,1.,0.],[1.,3.,0.],[0.,0.,1.]])
        for quality,target in (('survey',12),('standard',24),('fine',32)):
            plans = self.plan(law,quality=quality)
            n = math.ceil(target*2*.2e9/C0)
            self.assertEqual(plans[0]['shape'],(n,)*3)
            for d in plans:
                r = d['volume_resolution']
                self.assertTrue(r['automatic'])
                self.assertAlmostEqual(r['index'],2.)
                self.assertEqual(r['requested_ppw'],target)
                self.assertEqual(r['unresolved'],[])
                self.assertEqual(r['base_cells'],n)
            if quality!='survey':
                self.assertEqual(plans[1]['shape'],(math.ceil(1.6*n),)*3)

    def test_magnetic_and_loss(self):
        d, = self.plan(dict(diagonal=[1.,1.2,[2.,-.5]]),[1.3,-.4],volume_extrapolate=False)
        expected = math.sqrt(abs((2.-.5j)*(1.3-.4j)))
        self.assertAlmostEqual(d['volume_resolution']['index'],expected)

    def test_profile_support(self):
        law = dict(axis='x',at_m=[-1.,0.,1.],values=[5.,2.,8.])
        d = self.plan(law)[0]
        self.assertAlmostEqual(d['volume_resolution']['index'],math.sqrt(2.6))
        law.update(at_m=[-1.,-.001,0.,.002,1.],values=[7.,1.,4.,1.,8.])
        self.assertAlmostEqual(self.plan(law)[0]['volume_resolution']['index'],2.)

    def test_explicit_count(self):
        law = dict(diagonal=[4.]*3)
        d, = self.plan(law,volume_cells=13)
        self.assertEqual(d['shape'],(13,)*3)
        self.assertFalse(d['volume_resolution']['automatic'])
        self.assertIsNone(d['volume_resolution']['requested_ppw'])
        d, = self.plan(law,volume_cells=6)
        self.assertEqual(d['shape'],(math.ceil(12*.2e9/C0),)*3)

    def test_frequency_table(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp)/'property.csv'
            p.write_text('f_ghz,eps_real,eps_imag,mu_real,mu_imag\n.5,2,0,1,0\n1,4,0,1,0\n')
            a,b = solve(CUBE,[.5,1.],[5.],blocks=SIDE,materials={'m':dict(table=str(p))},
                        options=dict(volume_cells=12),progress=None,plan=True)
            self.assertAlmostEqual(a['volume_resolution']['index'],math.sqrt(2.))
            self.assertAlmostEqual(b['volume_resolution']['index'],2.)

    def test_independent_principal_values(self):
        from .test_regions import divided_box
        t,labels,spec = divided_box()
        names = ('a','b','cut')
        args = dict(frequencies=[.5],azimuths=[8.],progress=None,plan=True,
                    blocks=dict(zip(names,spec)),options=dict(volume_cells=8))
        # The two largest norms occur in different media.
        a, = solve((t,labels,names),materials=dict(left=dict(eps=4.),right=dict(mu=3.)),**args)
        self.assertAlmostEqual(a['volume_resolution']['index'],2.)

    def test_deferred(self):
        calls = []
        def law(p,g):
            calls.append(len(p))
            return 3.
        d, = self.plan(law,volume_extrapolate=False)
        self.assertEqual(calls,[])
        self.assertEqual(d['volume_resolution']['unresolved'],['m.eps'])
        r = solve(CUBE,[1.],[25.],blocks=SIDE,materials={'m':dict(eps=law)},
                  options=dict(threads=1,volume_extrapolate=False),progress=None)
        self.assertTrue(calls)
        info = r.diagnostics[0]
        self.assertLess(info['volume_resolution']['cells_per_wavelength'],24.)
        self.assertTrue(any('below the target' in t for t in info['alerts']))

    def test_invalid(self):
        for law in [dict(diagonal=[1.,1.,-1.]),dict(axis='x',at_m=[-1.,1.],values=[1.,10.])]:
            with self.assertRaises(ValueError):
                self.plan(law)
