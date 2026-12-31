"""Conserve the caller's memory ceiling through meshing and disk planning."""
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fullwave import solve
from orchestration.checks.full_wave.bodies import box


class ResourcePlan(unittest.TestCase):
    def setUp(self):
        self.body = box([-.1,-.03,-.007],[.1,.03,.007])
        self.opts = dict(quality='survey',minimum=96,threads=1)

    def test_available_changes(self):
        with TemporaryDirectory() as directory:
            opts = dict(self.opts,algorithm='axial',scratch_dir=directory,scratch_gb=.001)
            for before,after in ((800,1300),(1400,700)):
                # Output limit, original surface budget, then post-mesh reading.
                sequence = iter([1_500_000_000,before*10**6,after*10**6])
                with patch('fullwave.solver._memory_budget',side_effect=lambda _: next(sequence)):
                    d, = solve(self.body,[1.],[0.,15.],options=opts,plan=True,progress=None)
                cap = min(before,after)*10**6
                h = d['hierarchy']
                self.assertEqual(d['budget_bytes'],cap)
                self.assertEqual(h['allocate']+h['reserve'],cap)
                self.assertLessEqual(h['factor_allocate'],cap)
                self.assertLessEqual(h['solve_allocate'],cap)

    def test_refusal_at_plan_time_and_before_assembly(self):
        with TemporaryDirectory() as directory:
            opts = dict(self.opts,algorithm='dense',scratch_dir=directory,memory_gb=.05)
            with patch('fullwave.solver.shutil.disk_usage',return_value=SimpleNamespace(free=0)):
                messages = []
                info, = solve(self.body,[1.],[0.],options=opts,plan=True,progress=messages.append)
                for why in ('exceeds available budget','free temporary space'):
                    self.assertTrue(any(why in m for m in info['alerts']))
                    self.assertTrue(any(why in m for m in messages))
                with patch('fullwave.solver._run',side_effect=AssertionError('Unexpected solve')):
                    with self.assertRaisesRegex(ValueError,'free temporary space.*exceeds available budget'):
                        solve(self.body,[1.],[0.],options=opts,progress=None)

    def test_warning_precedes_assembly(self):
        messages = []
        opts = dict(self.opts,minimum=40,angular_interpolation=False)
        with patch('fullwave.solver._run',side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                solve(self.body,[1.],[0.],options=opts,progress=messages.append)
        self.assertTrue(any('coarse ungraded crease' in s for s in messages))
