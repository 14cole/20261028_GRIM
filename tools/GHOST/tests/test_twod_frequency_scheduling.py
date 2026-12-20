"""Keep Automatic's dense scheduling decision conservative and reproducible."""
from threading import Event
import unittest
from unittest.mock import patch

from ghost_backend.execution import frequency_sweep as fs


def unit(frequency, ram, cost, backend='dense', **kw):
    return dict(frequency=frequency, memory_gib=ram, cost=cost, angle_batch_size=256,
                cpus=1, temporary_disk_bytes=0, selection=dict(selected=backend), **kw)


class DenseSweepTests(unittest.TestCase):
    def setUp(self):
        self.jobs = [unit(3., 2.8, 80), unit(1., 1., 15), unit(2., .8, 10)]
        self.opts = dict(assembly_threads=4, blas_threads=4)
        self.args = dict(frequencies_ghz=[1., 2., 3.])
        self.serial = [dict(j, cost=j['cost']/4, cpus=4) for j in self.jobs]

    def decide(self, available=3.):
        return fs._prefer_serial_dense(self.jobs, available, 4, self.args, self.opts, 4.5)

    def test_parent_must_beat_isolated_jobs_alone(self):
        with patch.object(fs, '_plan', return_value=self.serial) as price:
            self.assertTrue(self.decide())
            price.assert_called_once_with(self.args, self.opts, False, [1., 2., 3.], 1, 4.5, 4)
            self.serial[0]['cost'] = 80
            self.assertFalse(self.decide())
        self.assertEqual([r['cpus'] for r in self.jobs], [1, 1, 1])

    def test_co_resident_and_small_jobs_keep_the_pool(self):
        with patch.object(fs, '_plan') as price:
            self.assertFalse(self.decide(3.6))
            self.jobs[0]['cost'] = 1.
            self.assertFalse(self.decide())
            price.assert_not_called()

    def test_missing_disk_and_hierarchical_jobs_are_excluded(self):
        with patch.object(fs, '_plan') as price:
            self.jobs[0]['selection']['selected'] = 'compressed'
            self.assertFalse(self.decide())
            self.jobs[0]['selection']['selected'] = 'dense'
            self.jobs[0]['temporary_disk_bytes'] = 200
            self.assertFalse(self.decide())
            self.jobs.pop(0)
            self.assertFalse(self.decide())
            price.assert_not_called()

    def test_refuse_unfunded_or_different_parent_plan(self):
        for change in (dict(memory_gib=4.51), dict(paired_memory_gib=4.51),
                       dict(angle_batch_size=128), dict(selection={'selected': 'compressed'}),
                       dict(temporary_disk_bytes=1)):
            candidate = [dict(self.serial[0], **change)] + self.serial[1:]
            with self.subTest(change=change), patch.object(fs, '_plan', return_value=candidate):
                self.assertFalse(self.decide())
        with patch.object(fs, '_plan', return_value=self.serial[:2]):
            self.assertFalse(self.decide())

    def test_explicit_thread_limits(self):
        self.opts.update(assembly_threads=1, blas_threads=1)
        with patch.object(fs, '_plan') as price:
            self.assertFalse(self.decide())
            price.assert_not_called()
        self.opts.update(assembly_threads='auto', blas_threads='auto')
        with patch.object(fs, '_plan', return_value=self.serial):
            self.assertTrue(self.decide())

    def test_planning_cancellation(self):
        event = Event()
        event.set()
        self.args['abort_event'] = event
        with self.assertRaises(InterruptedError):
            self.decide()
