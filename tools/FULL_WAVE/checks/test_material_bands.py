"""Independent frequency controls for scalar law tables and material regions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from fullwave import solve
from fullwave.band_laws import inspect
from fullwave.frequency import bands
from orchestration.checks.full_wave.bodies import box


WALL = dict(minus='pec',plus='air')
BULK = dict(minus='d',plus='air')
BOX = box([0.]*3,[.041,.053,.029])+[.21,-.28,.064]
SHEET = BOX[[2,8]]
OPTIONS = dict(quality='survey',minimum=26,interior_points=0,symmetry=False,
               threads=1,frequency_tolerance=.0002)


def inputs(law,mat=None,f=None,root='.'):
    return dict(mesh=SHEET if 'sheet' in law else BOX,azimuths=[9.,55.],elevations=[16.],
                frequencies=np.linspace(.61,.63,31)[::-1] if f is None else f,
                blocks={'*':law},materials=mat,progress=None,root=root)


class MaterialBands(unittest.TestCase):
    def test_avoid_poles_and_transitions(self):
        def material(*eps):
            return {chr(100+i):dict(eps=e) for i,e in enumerate(eps)}
        for law,m in [(BULK,material(2.6)),(BULK,material([1.005,-.002])),
                      (BULK,material([2.6,-.1],[2.6,-.1])),(BULK,material([12.,-.4])),
                      (BULK,material([2.1,-1.e-10])),(dict(WALL,impedance=[5.,201.]),None),
                      (dict(WALL,impedance=377.),None),(dict(sheet=0.),None)]:
            with self.subTest(law=law,materials=m):
                p = inspect(np.linspace(.5,.52,80),{'*':law},m,'.')
                self.assertFalse(p.active)
                self.assertTrue(p.reason)
        air = solve(**inputs(BULK,material(1.)),options=OPTIONS)
        self.assertFalse(np.any(air.field))
        self.assertTrue(all(d['dof']==0 and d['frequency_policy']['direct_reason']
                            for d in air.diagnostics))

    def test_do_not_skip_invalid_or_zero_interfaces(self):
        with TemporaryDirectory() as root:
            table = Path(root,'m.csv')
            header = 'FrequencyGHz,eps_real,eps_imag,mu_real,mu_imag\n'
            table.write_text(header+'.6,2,-.08,1,0\n.61,1,0,1,0\n.62,2,-.08,1,0\n')
            args = inputs(BULK,dict(d={'table':'m.csv'}),np.array([.6,.61,.62]),root)
            result = solve(**args,options=OPTIONS)
            self.assertTrue(all(d['frequency_policy']['direct_reason'] for d in result.diagnostics))
            self.assertEqual(result.diagnostics[1]['dof'],0)
            self.assertTrue(np.all(result.field[:,:,1]==0))
            self.assertFalse(result.diagnostics[2]['mesh_reused'])
            table.write_text(header+'.6,2,-.08,1,0\n.61,-2,-.05,1,0\n.62,2,-.08,1,0\n')
            result = solve(**args,options=OPTIONS)
            self.assertTrue(all(d['frequency_policy']['direct_reason'] for d in result.diagnostics))
            self.assertIn('sign_changing_media',result.diagnostics[1])
            self.assertNotIn('sign_changing_media',result.diagnostics[2])
            self.assertGreater(result.diagnostics[1]['dof'],0)
            table.write_text(header+'.6,2,-.08,1,0\n.61,-2,0,1,0\n.62,2,-.08,1,0\n')
            with self.assertRaisesRegex(ValueError,'needs measured loss'):
                solve(**args,options=OPTIONS)

    def test_rapid_change(self):
        with TemporaryDirectory() as root:
            csv = Path(root,'z.csv')
            csv.write_text('Frequency_GHz,Resistance_Ohm,Reactance_Ohm\n'
                           '.6,100,14\n.62,100,14\n.62001,320,11\n.64,100,15\n')
            f = np.linspace(.6,.64,75)
            policy = inspect(f,{'*':dict(sheet=csv.name)},None,root)
            self.assertLess(policy.fraction,1.e-6)
            self.assertFalse(policy.active)
            self.assertTrue(all(layout is None for _,layout in bands(f,SHEET,policy=policy)))


if __name__=='__main__':
    unittest.main()
