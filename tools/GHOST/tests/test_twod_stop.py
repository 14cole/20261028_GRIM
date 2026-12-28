"""Stopping a sweep whose frequencies run in processes of their own (ghost_backend/execution/frequency_sweep.py).

    python -m unittest tests.test_twod_stop      # from the GHOST folder
"""
import threading
import unittest
from unittest.mock import patch

import numpy as np

from ghost_backend.execution import frequency_sweep
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.twod import solver


def cylinder(radius=1., count=360):
    t = -2*np.pi*np.arange(count+1)/count
    points = radius*np.column_stack((np.cos(t), np.sin(t)))
    lines = ['Title: cylinder', 'Segment: metal 2', 'properties: 2 -20 0 0 0']
    lines += [' '.join('{:.12g}'.format(v) for v in (*a, *b)) for a, b in zip(points, points[1:])]
    return specified_mesh_snapshot(build_geometry_snapshot(*parse_geometry('\n'.join(
        lines+['IBCS_Resistances:', '', 'Dielectrics:', '', '']))), dict(panels_per_wavelength=20))


class Sweep:
    """Six frequencies in two processes. ``solving`` is set once a process has reported progress."""
    def __init__(self):
        self.abort, self.solving, self.end = threading.Event(), threading.Event(), None
        self.executor = None
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        def pool(**options):
            self.executor = original(**options)
            return self.executor

        def progress(done, total, message):
            if done:
                self.solving.set()
        original = frequency_sweep.ProcessPoolExecutor
        arguments = dict(geometry_snapshot=cylinder(), frequencies_ghz=[4+.01*i for i in range(6)],
                         elevations_deg=np.arange(0., 360., 5.).tolist(), geometry_units='meters', material_base_dir=None,
                         abort_event=self.abort, progress_callback=progress)
        try:
            with patch.object(frequency_sweep, 'ProcessPoolExecutor', pool):
                self.end = frequency_sweep.compute_parallel(solver.solve_monostatic_rcs_2d, arguments, None, None,
                                                            dict(factorization='dense'), 'double', False, 2, 6.)
        except BaseException as error:
            self.end = error

    def processes(self):
        return list((self.executor._processes or {}).values())

    def close(self):
        """End what a failed test leaves behind."""
        if self.thread.is_alive() and self.executor is not None:
            for process in self.processes():
                process.kill()


class Stop(unittest.TestCase):
    def sweep(self):
        sweep = Sweep()
        self.addCleanup(sweep.close)
        self.assertTrue(sweep.solving.wait(60.), sweep.end)
        return sweep

    def test_a_sweep_ends_as_soon_as_its_solves_have_stopped(self):
        waited, wait = [], frequency_sweep.wait

        def patient(futures, timeout=None, **options):
            if options:
                return wait(futures, timeout=timeout, **options)
            done, left = wait(futures, timeout=30.)         # after Stop, with time for a slow computer
            waited.append(len(left))
            return done, left
        with patch.object(frequency_sweep, 'wait', patient):
            sweep = self.sweep()
            processes = sweep.processes()
            sweep.abort.set()
            sweep.thread.join(30.)
        self.assertIsInstance(sweep.end, InterruptedError)
        self.assertEqual(waited, [0])                       # for the solves, which all see it, and not for the processes
        self.assertFalse(any(process.is_alive() for process in processes))

    def test_a_process_that_was_ended_cannot_block_it(self):
        def ended(executor, stop, *arguments):
            lock = getattr(getattr(stop, '_cond', None), '_lock', None)
            if lock is not None:                            # an Event, and the process is ended while it asks it
                lock.acquire()
            next(iter(executor._processes.values())).kill()
            return close(executor, stop, *arguments)
        close = frequency_sweep._close
        with patch.object(frequency_sweep, '_close', ended):
            sweep = self.sweep()
            sweep.abort.set()
            sweep.thread.join(30.)
        self.assertFalse(sweep.thread.is_alive(), 'The sweep did not end.')
        self.assertIsInstance(sweep.end, InterruptedError)


if __name__ == '__main__':
    unittest.main()
