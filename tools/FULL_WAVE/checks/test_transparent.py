"""Independent small-contrast limits, phase, field corrections and power."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import numpy as np

from fullwave import solve
from fullwave.files import frame
from fullwave.materials import C0
from orchestration.checks.full_wave.bodies import box,turned
from .contrast import setup
from .power_cases import matrix
from .test_regions import divided_box


class Transparent(unittest.TestCase):
    def test_box(self):
        args,expected = setup('box',.86,'lossy',1.e-5,False)
        opts = dict(minimum=50,threads=1)
        d, = solve(**args,options=opts,plan=True)
        uncorrected, = solve(**args,options=dict(opts,air_reference=False),plan=True)
        self.assertGreater(d['estimated_seconds'],uncorrected['estimated_seconds'])
        self.assertTrue(d['air_reference']['automatic'])
        r = solve(**args,options=opts)
        p, = r.diagnostics
        x = r.field.reshape(-1,4)
        self.assertGreater(p['air_reference']['reference_over_peak'],1.)
        self.assertLess(np.max(abs(x-expected))/np.max(abs(expected)),.035)
        self.assertLess(p['relative_residual'],1.e-9)
        self.assertTrue(all('double' in name for name in p['factors']))
        json.dumps(p,allow_nan=False)
        with TemporaryDirectory() as folder:
            y = solve(**args,options=dict(opts,scratch_dir=folder,air_reference=True))
            np.testing.assert_allclose(y.field,r.field,rtol=1.e-7,atol=1.e-13)

    def test_joint(self):
        t,labels,spec = divided_box()
        names = ('a','b','cut')
        s = 1.e-5
        g = .32
        law = np.array([1.-.05j,.4-.1j])
        props = {name:dict(eps=1.+s*v) for name,v in zip(('left','right'),law)}
        az,el = [7.,41.,75.,172.],[16.]
        r = solve((t,labels,names),[g],az,el,materials=props,blocks=dict(zip(names,spec)),
                  progress=None,options=dict(threads=1,minimum=100))
        d = r.diagnostics[0]
        self.assertEqual(d['air_reference']['regions'],2)
        # Direct first derivatives for the two cubes, including translation.
        q = frame(az,el)[0]
        k = 2.e9*np.pi*g/C0
        v = .001*np.sinc(.1*k*q/np.pi).prod(1)
        expect = v*(np.exp(.1j*k*q[:,0,None]*[-1.,1.])@law)*(s*k*k/(4*np.pi))
        truth = expect[:,None]*[1.,1.,0.,0.]
        self.assertLess(np.max(abs(r.field[:,0,0]-truth))/np.max(abs(truth)),.03)

    def test_power(self):
        # Forward V stays fixed, H changes sign. Use the archive field to
        # check extinction, including the result of subtracting the air solve.
        g = .43
        props = dict(blocks={'*':dict(minus='d',plus='air')},materials={'d':dict(eps=1.002-.0003j)})
        for algorithm,obj in [('dense',box([0.]*3,[.092,.067,.055])),
                              ('cyclic',turned([(0.,0.),(.04,0.),(.04,.08),(0.,.08)],sides=16))]:
            with self.subTest(algorithm=algorithm):
                options = dict(algorithm=algorithm,minimum=40,symmetry=algorithm=='cyclic',
                               threads=1,power_check='passive')
                out = solve(obj,[g],[33.,195.],[-21.],transmitter=(15.,21.),
                            options=options,progress=None,**props)
                d = out.diagnostics[0]
                m = out.field[1,0,0,[0,2,3,1]].reshape(2,2)*np.array([[1.],[-1.]])
                expected = (1j*C0/(g*1.e9))*(m-m.T.conj())
                actual = matrix(d['power_check']['extinction_m2'])
                np.testing.assert_allclose(actual,expected,atol=3.e-13,rtol=1.e-6)

    def test_refuse(self):
        args,_ = setup('box',.86,'dielectric',.01,True)
        for opts in [dict(precision='mixed'),dict(algorithm='hierarchical'),
                     dict(volume_cells=10,air_reference=True),dict(air_reference='yes')]:
            with self.subTest(opts=opts),self.assertRaisesRegex(ValueError,'air_reference'):
                solve(**args,options=opts,plan=True)
        for b in [None,{'*':dict(sheet=0.)}]:
            with self.assertRaisesRegex(ValueError,'air_reference'):
                solve(args['mesh'],[1.],[0.],blocks=b,options=dict(air_reference=True),plan=True,progress=None)

    def test_dispersive_boundary(self):
        args,_ = setup('box',.86,'dielectric',.01,True)
        with TemporaryDirectory() as folder:
            Path(folder,'wall.csv').write_text(
                'frequency_GHz,eps_real,eps_imag,mu_real,mu_imag\n'
                '.25,1.003,0,1,0\n.3,1,0,1,0\n.35,1.15,0,1,0\n',encoding='utf8')
            args.update(materials={'body':dict(table='wall.csv')},root=folder,frequencies=[.25,.3,.35])
            options = dict(minimum=50,threads=1)
            result = solve(**args,options=options)
            np.testing.assert_array_equal(result.field[:,:,1],0.)
            for i in [0,2]:
                self.assertTrue(any('reference changes' in s for s in result.diagnostics[i]['alerts']))
            corrected = solve(**args,options=dict(options,air_reference=True),plan=True)
            self.assertEqual(['air_reference' in d for d in corrected],[True,False,True])
