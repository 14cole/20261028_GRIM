"""Conserve the caller's memory ceiling through meshing and disk planning."""
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from fullwave import solve, plan_summary
from fullwave.forecast import sweep_bytes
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
                system_cap = cap - d['sweep_bytes']
                self.assertEqual(h['allocate']+h['reserve'],system_cap)
                self.assertLessEqual(h['factor_allocate'],system_cap)
                self.assertLessEqual(h['solve_allocate'],system_cap)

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

    def test_summary_counts_refinement_and_retained_fields(self):
        with TemporaryDirectory() as path:
            opts = dict(self.opts,verify=True,scratch_dir=path,algorithm='dense')
            plan = solve(self.body,[.5,.51],[21.,34.,93.],options=opts,plan=True,progress=None)
        total = plan_summary(plan)
        self.assertEqual(total['frequencies'],2)
        self.assertEqual(total['grids'],4)
        self.assertAlmostEqual(total['estimated_seconds'],sum(d['estimated_seconds'] for d in plan))
        self.assertGreater(total['estimated_disk_bytes'],0)
        self.assertEqual(total['estimated_disk_bytes'],max(d['estimated_disk_bytes'] for d in plan))
        self.assertEqual(total['estimated_bytes'],max(d['estimated_bytes'] for d in plan))
        reserve = sweep_bytes((3,1,2,4),True)
        self.assertGreater(reserve,sweep_bytes((3,1,2,4),False))
        self.assertTrue(all(d['sweep_bytes']==reserve for d in plan))
        self.assertFalse(total['over_budget'])
        with self.assertRaises(ValueError):
            plan_summary([])

    def test_long_axis_before_direction_allocation(self):
        opts = dict(self.opts,memory_gb=.05)
        with patch('fullwave.solver.frame',side_effect=AssertionError('Allocated directions')):
            with self.assertRaisesRegex(ValueError,'sweep workspace'):
                solve(self.body,[.5],range(5000),range(30),options=opts,plan=True,progress=None)

    def test_air_also_needs_the_output(self):
        plan = solve(self.body,[.5,.6],[0.,30.],blocks={'*':dict(minus='air',plus='air')},
                     plan=True,progress=None)
        total = plan_summary(plan)
        self.assertEqual(total['sweep_bytes'],total['estimated_bytes'])
        self.assertGreater(total['estimated_bytes'],0)
        self.assertEqual(total['estimated_seconds'],0)
        self.assertEqual(total['estimated_disk_bytes'],0)

    def test_volume_shortage_at_plan_time(self):
        body = box([-.03]*3,[.03]*3)
        opts = dict(self.opts,volume_cells=12,memory_gb=.05)
        desc = dict(materials={'body':dict(eps=2.)},
                    blocks={'*':dict(minus='body',plus='air')},options=opts)
        plan = solve(body,[.5],[0.],**desc,plan=True,progress=None)
        self.assertTrue(plan_summary(plan)['over_budget'])
        self.assertTrue(any('sweep workspace' in s for s in plan[0]['alerts']))
        with self.assertRaisesRegex(ValueError,'memory budget'):
            solve(body,[.5],[0.],**desc,progress=None)
