"""Protect both measured grids when applying an optional round-body correction."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

from fullwave import solve, Options
from fullwave.refinement import project_rings
from fullwave.review import review, read
from fullwave.solver import _PROFILES
from orchestration.checks.full_wave import bodies


class RingChange(unittest.TestCase):
    def setUp(self):
        self.mesh = bodies.turned([(0.,.045),(.04,.045),(.04,-.045),(0.,-.045)],24)
        self.kw = dict(mesh=self.mesh,frequencies=[.4],azimuths=[11.,21.],
                       elevations=[-12.,8.],progress=None)
        self.opts = dict(smooth_rings=True,ring_extrapolate=True,threads=1)

    def test_round_trip(self):
        # Exercise the full pipeline at smaller minimum panel counts.
        small = dict(standard=(.175,.65,210),fine=(.115,.52,430))
        with patch.dict(_PROFILES,small):
            a,b = solve(**self.kw,options=self.opts,plan=True)
            ratio = b['target_m']/a['target_m']
            self.assertGreater(b['dof'],a['dof'])
            result = solve(**self.kw,options=self.opts)
            direct = [solve(**self.kw,options=dict(smooth_rings=True,quality=q,threads=1)).field
                      for q in ('fine','standard')]
        row, = result.diagnostics
        self.assertTrue(row['ring_extrapolation']['applied'])
        factor = ratio**2/(1.-ratio**2)
        self.assertAlmostEqual(row['extrapolation_scale'],factor)
        f,c = direct
        np.testing.assert_allclose(result.field,f+factor*(f-c),rtol=1.e-9,atol=1.e-13)
        for x,y in zip(result.comparison(),direct):
            np.testing.assert_allclose(x,y,rtol=1.e-9,atol=1.e-13)
        with TemporaryDirectory() as folder:
            path = Path(folder)/'pair.grim'
            result.save(path)
            archive = read(path,refined=True)
            np.testing.assert_allclose(archive.field,result.field)
            np.testing.assert_allclose(archive.delta,f-c,rtol=1.e-9,atol=1.e-13)
            output = review(path)
            self.assertIn('before extrapolation',output['comparison'])
            self.assertEqual(len(output['frequencies']),1)

    def test_restrictions(self):
        with self.assertRaisesRegex(ValueError,'ring_extrapolate'):
            Options(ring_extrapolate=1).settings()
        for bad in [dict(smooth_rings=False),dict(quality='fine'),dict(minimum=200),
                    dict(share=0.),dict(spacing=.15),dict(grading=.5)]:
            with self.subTest(bad=bad),self.assertRaisesRegex(ValueError,'ring_extrapolate'):
                solve(**self.kw,options={**self.opts,**bad},plan=True)
        for kw in [dict(transmitter=[10.,0.]),
                   dict(blocks={'*':dict(minus='pec',plus='air',impedance=[20.,0.])})]:
            with self.assertRaisesRegex(ValueError,'ring_extrapolate'):
                solve(**self.kw,options=self.opts,plan=True,**kw)

    @staticmethod
    def info():
        return dict(alerts=[],notes=[],target_m=.5,coarser=dict(target_m=1.,dof=5),dof=9,
                    mesh_comparison=dict(panel_ratio=2.,edge_ratio=.7,identical=False))

    def test_guards_and_cancel(self):
        field = np.ones((3,4),complex)
        for changed,earlier in [({},field*0.),({'identical':True},field),
                                ({'edge_ratio':1.},field),({'panel_ratio':.8},field)]:
            info = self.info()
            info['mesh_comparison'].update(changed)
            y = field.copy()
            project_rings(y,earlier,info)
            np.testing.assert_array_equal(y,field)
            self.assertTrue(info['alerts'])
            self.assertFalse(info['ring_extrapolation']['applied'])
            self.assertNotIn('extrapolation_scale',info)
        y = field.copy()
        with self.assertRaises(InterruptedError):
            project_rings(y,.98*field,self.info(),lambda: True)
        np.testing.assert_array_equal(y,field)

    def test_move_near_null(self):
        y = np.array([[1.,.1,.001,.001]],complex)
        coarse = np.array([[1.,.18,.004,.004]],complex)
        info = self.info()
        project_rings(y,coarse,info)
        shift = info['ring_extrapolation']
        self.assertEqual((shift['main_over_1db'],shift['weak_over_3db']),(1,2))
        self.assertTrue(info['alerts'])
        self.assertAlmostEqual(abs(y[0,2]),0.)
