"""Bistatic polarization cancellation in weak scalar transmission."""
import json
from unittest import TestCase

import numpy as np

from fullwave import solve
from fullwave.files import frame
from fullwave.transparent import polarization_nulls
from .contrast import geometry


class PolarizationNulls(TestCase):
    def test_magnetic_dual(self):
        r,q = frame([90.],[0.])
        tx = frame(0.,0.)
        data = np.array([[4.,3.,0.,0.]],complex)
        a = polarization_nulls([(1.03,1.)],r,q,tx,data,None)
        b = polarization_nulls([(1.,1.01-.02j)],r,q,tx,data,None)
        c = polarization_nulls([(1.03,1.),(1.,1.01-.02j)],r,q,tx,data,None)
        for s,ch in [(a,'HH'),(b,'VV')]:
            self.assertEqual(s['total'],3)
            self.assertEqual(s['above_numerical_floor'],1)
            self.assertEqual(s['largest']['channel'],ch)
        self.assertEqual(c['total'],2)
        self.assertEqual(c['above_numerical_floor'],0)
        with self.assertRaises(InterruptedError):
            polarization_nulls([(1.001,1.)],r,q,tx,data,lambda:True)

    def test_off_axis(self):
        # V at zero receive elevation points along -z, orthogonal to
        # transmitted H at every transmitter direction.
        r,q = frame(np.linspace(21.,50.,4113),[0.])
        tx = frame(2.,27.)
        data = np.full((len(r),4),1.e-23j)
        data[13,1] = 1.j
        data[4104,2] = 2.e-10
        u = polarization_nulls([(1.0001-.00001j,1.)],r,q,tx,data,None)
        self.assertEqual(u['total'],len(r))
        self.assertEqual(u['above_numerical_floor'],1)
        self.assertEqual(u['largest'],dict(channel='VH',field_m=2.e-10,look_index=4104))

    def test_bistatic_field(self):
        args = dict(mesh=geometry('box'),frequencies=[.185],azimuths=[21.,50.],
                    elevations=[-10.,0.],transmitter=(2.,27.),
                    materials={'m':dict(eps=1.0001-.00001j)},
                    blocks={'*':dict(minus='m',plus='air')},progress=None)
        d = solve(**args,options=dict(minimum=50,threads=1)).diagnostics[0]
        json.dumps(d,allow_nan=False)
        u = d['air_reference']['first_order_nulls']
        self.assertEqual(u['total'],2)
        self.assertEqual(u['above_numerical_floor'],2)
        self.assertEqual(u['largest']['channel'],'VH')
        self.assertIn(u['largest']['look_index'],[1,3])
        self.assertTrue(any('First-order scattering' in a for a in d['alerts']))
