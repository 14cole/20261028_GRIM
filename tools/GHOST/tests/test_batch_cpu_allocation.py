"""Unattended batch CPU accounting and resolution of its planning workers."""
import unittest
from unittest.mock import patch

from ghost_backend.execution import options
from ghost_backend.hpc import scheduler
from ghost_backend.runs.execution import driver_execution


class TestBatchCpuAllocation(unittest.TestCase):
    def test_unattended_uses_all_granted_cpus(self):
        with patch.object(options, '_usable_logical_cpus', return_value=8), \
                patch.object(options, '_quota_cpu_budget', side_effect=lambda count: min(6, count)), \
                patch.object(options, 'physical_core_count', return_value=4):
            self.assertEqual(scheduler.detect_cores(), 6)
            self.assertEqual(scheduler.planning_worker_count(20, 20), 6)
            with options.cpu_allocation_scope(2):
                self.assertEqual(scheduler.detect_cores(), 2)
                self.assertEqual(scheduler.planning_worker_count(20, 20), 2)

    def test_windows_process_cap_leaves_total_cpu_grant_available(self):
        for platform, expected in [('win32', 61), ('linux', 96)]:
            with self.subTest(platform=platform), patch.object(options.sys, 'platform', platform), \
                    patch.object(options, '_usable_logical_cpus', return_value=96), \
                    patch.object(options, '_quota_cpu_budget', side_effect=lambda count: count):
                self.assertEqual(scheduler.detect_cores(), 96)
                self.assertEqual(scheduler.planning_worker_count(96, 96), expected)

    def test_one_cpu_quota_reaches_upfront_blas_reservation(self):
        @driver_execution
        def capture():
            return options.allocated_cpu_budget(), options.blas_thread_reservation()

        with patch.object(options, '_usable_logical_cpus', return_value=8), \
                patch.object(options, '_quota_cpu_budget', return_value=1):
            self.assertEqual(capture(), (1, 1))
