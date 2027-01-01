from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fullwave.materials import read_table, bulk, impedance


class Tables(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.p = self.root/'input.csv'

    def write(self, text):
        self.p.write_text(text, encoding='utf-8-sig')

    def test_nominal(self):
        self.write('# demo\nReactance (Ω),Freq [MHz],Resistance ohms\n -10,2000,30\n\n20,1000,2\n')
        self.assertAlmostEqual(impedance('input.csv', 1.5, self.root), 16+5j)
        with self.assertRaises(ValueError):
            impedance('input.csv', .99, self.root)
        self.write('eps-r real,Mu_R_imag,FrequencyGHz,Relative Permeability Real,Epsilon_r Imag\n'
                   '3,0,1,1,-.1\n4,-.1,2,2,-.2\n')
        eps, mu = bulk({'table': 'input.csv'}, 1.5, self.root)
        self.assertAlmostEqual(eps, 3.5-.15j)
        self.assertAlmostEqual(mu, 1.5-.05j)
        self.assertEqual(bulk({'eps': [3, -.2]}, 7., self.root), (3-.2j, 1))

    def test_invalid(self):
        header = 'f_hz,resistance_ohm,reactance_ohm\n'
        for data in ['1e9,-1,0', '0,1,0', '1e9,1,NaN', '1e9,1,2 #x', '1e9,1,0\n1000000000,3,2',
                     '1e9,0', '1e9,1,2,3']:
            self.write(header+data)
            with self.subTest(data=data), self.assertRaises(ValueError):
                read_table(self.p)
        for bad in ['f', 'Hz', 'frequencyft', 'resistance Ω', 'reactance-ohm']:
            self.write(header.replace('f_hz', bad)+'1,0,0')
            with self.assertRaises(ValueError):
                read_table(self.p)
        with self.assertRaises(ValueError):
            bulk({'mu': [2., .1]}, 1, self.root)


    def test_sweep_admission(self):
        from unittest.mock import patch
        from fullwave import solve
        from orchestration.checks.full_wave.bodies import box
        t = box([-.02]*3,[.02]*3)
        args = dict(frequencies=[1.2,1.3,1.7],azimuths=[11.],
                    progress=None,options=dict(quality='survey',minimum=32,threads=1),
                    root=self.root)
        sheet = {'*':{'sheet':self.p.name}}
        wall = {'*':dict(minus='pec',plus='air',impedance=self.p.name)}
        self.write('f_ghz,resistance_ohm,reactance_ohm\n1,30,15\n1.5,56,2\n')
        with patch('fullwave.solver._run',side_effect=AssertionError('entered assembly too soon')):
            for model,mesh in ((sheet,t[:2]),(wall,t)):
                with self.assertRaisesRegex(ValueError,'1.7 GHz outside'):
                    solve(mesh,blocks=model,**args)
        self.write('f_ghz,eps_real,eps_imag,mu_real,mu_imag\n1,2,-.1,1,0\n1.5,2.1,0,1,0\n')
        args.update(blocks={'*':dict(minus='d',plus='air')},materials={'d':dict(table=self.p.name)})
        with patch('fullwave.solver._run',side_effect=AssertionError('unexpected surface assembly')), \
                patch('fullwave.volume._grid',side_effect=AssertionError('unexpected FFT grid')):
            for volume in (None,6):
                args['options']['volume_cells'] = volume
                with self.assertRaisesRegex(ValueError,'1.7 GHz outside'):
                    solve(t,**args)

    def test_read_table_once_in_direct_run(self):
        from unittest.mock import patch
        import numpy as np
        from fullwave import solve
        from fullwave.materials import _read_table
        from orchestration.checks.full_wave.bodies import box
        t = box([-.02]*3,[.02]*3)
        opts = dict(quality='survey',minimum=32,threads=1)
        args = dict(frequencies=[.7,.5,.9],azimuths=[18.,24.],progress=None,options=opts,
                    root=self.root,transmitter=(20.,10.))
        self.write('f_ghz,resistance_ohm,reactance_ohm\n.5,30,-15\n.9,190,2\n')
        scene = dict(minus='pec',plus='air',impedance=self.p.name)
        with patch('fullwave.materials._read_table',wraps=_read_table) as reader:
            whole = solve(t,blocks={'*':scene},**args)
            self.assertEqual(reader.call_count,1)
        self.assertEqual(scene['impedance'],self.p.name)
        for i,f in enumerate(args['frequencies']):
            spec = dict(scene,impedance=impedance(self.p.name,f,self.root))
            one = solve(t,blocks={'*':spec},**dict(args,frequencies=[f]))
            np.testing.assert_allclose(whole.field[:,:,i],one.field[:,:,0],rtol=1.e-11,atol=1.e-13)
        self.write('f_ghz,eps_real,eps_imag,mu_real,mu_imag\n.5,1.2,-.1,1,0\n.9,2.1,0,1,0\n')
        side = {'*':dict(minus='d',plus='air')}
        for cells in (None,6):
            opts['volume_cells'] = cells
            with patch('fullwave.materials._read_table',wraps=_read_table) as reader:
                out = solve(t,blocks=side,materials={'d':dict(table=self.p.name)},**args)
                self.assertEqual(reader.call_count,1)
                self.assertGreater(abs(out.field[:,:,1]-out.field[:,:,2]).max(),1.e-8)
