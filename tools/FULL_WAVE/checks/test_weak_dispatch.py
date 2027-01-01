"""Only automatic scalar small bistatic jobs may change formulation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import numpy as np

from fullwave import Options,solve,mean_field,volume,solver
from .weak_boxes import problem,reference


class WeakSelection(TestCase):
    def test_plan_and_result(self):
        args = problem('oblong',1.e-5,n=None)
        planned = solve(**args,plan=True)
        self.assertEqual(len(planned),2)
        self.assertTrue(all(d['automatic_weak_volume'] for d in planned))
        out = solve(**args)
        d, = out.diagnostics
        self.assertTrue(d['automatic_weak_volume'])
        self.assertTrue(d['static_mean']['applied'])
        self.assertTrue(d['static_mean']['reused'])
        self.assertIn('extrapolation_scale',d)
        self.assertGreater(d['static_mean']['first_order_nulls']['above_numerical_floor'],0)
        self.assertEqual(d['sweep_bytes'],planned[-1]['sweep_bytes'])
        json.dumps(d,allow_nan=False)
        y,b = reference('oblong',1.e-5)
        self.assertLess(np.max((abs(y-out.field.reshape(-1,4))+b)/abs(y)),.02)
        self.assertFalse(mean_field.feasible(planned,planned[-1]['estimated_bytes']-1))
        with patch.object(mean_field,'AUTO_CELL_LIMIT',50):
            self.assertFalse(mean_field.feasible(planned,10**10))

    def test_selection(self):
        args = problem('strip',1.e-4)
        def eligible(options=Options(),**params):
            def v(key):
                return params.get(key,args[key])
            return mean_field.candidate(v('mesh'),v('blocks'),v('materials'),'.',
                                        options,np.array(v('frequencies')))
        self.assertTrue(eligible())
        for s in (dict(minimum=90),dict(air_reference=True),dict(air_reference=False),
                  dict(algorithm='dense'),dict(algorithm='loop_tree'),dict(align=False),
                  dict(frequency_tolerance=.001),dict(band_mesh=True),dict(volume_cells=10)):
            self.assertFalse(eligible(Options(**s)))
        self.assertTrue(eligible(Options(verify=True,power_check='passive')))
        self.assertFalse(eligible(frequencies=[*args['frequencies'],1.]))
        self.assertFalse(eligible(materials={'body':dict(eps=1.)}))
        self.assertFalse(eligible(materials={'body':dict(mu=1.1)}))
        self.assertFalse(eligible(materials={'body':dict(table='invalid.csv')}))
        self.assertFalse(eligible(blocks={'*':dict(minus='body',plus='air',sheet=1.)}))
        self.assertFalse(eligible(mesh=np.tile(args['mesh'],(1000,1,1))))
        self.assertNotIn('automatic_weak_volume',solve(**args,plan=True)[0])

    def test_fallback_and_interrupt(self):
        args = problem('oblong',1.e-4,n=None)
        args['options'].update(quality='survey')
        with patch.object(volume,'solve_volume',side_effect=ValueError("too thin")):
            d, = solve(**args,plan=True)
            self.assertIn('air_reference',d)
        with patch.object(volume,'solve_volume',side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                solve(**args,plan=True)
        args['transmitter'] = None
        with patch.object(volume,'solve_volume',side_effect=AssertionError):
            d, = solve(**args,plan=True)
            self.assertIn('air_reference',d)

    def test_separate_checkpoints(self):
        args = problem('oblong',1.e-4,n=None)
        args['options'].update(quality='survey')
        args.update(azimuths=[10.,20.],elevations=[0.])
        with TemporaryDirectory() as folder:
            args['resume_dir'] = folder
            a = solve(**args)
            self.assertEqual(len(list(Path(folder).glob('*.grim'))),1)
            b = solve(**args)
            self.assertTrue(b.diagnostics[0]['resumed'])
            self.assertTrue(b.diagnostics[0]['automatic_weak_volume'])
            np.testing.assert_array_equal(a.field,b.field)
            # A different available RAM budget can change the method
            # with identical user inputs. Must not consume the FFT file.
            with patch.object(mean_field,'feasible',return_value=False), \
                    patch.object(solver,'_model',side_effect=InterruptedError):
                with self.assertRaises(InterruptedError):
                    solve(**args)
