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
