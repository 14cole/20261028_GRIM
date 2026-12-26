"""Check that the window leaves the size of a 2-D solve to the memory check, whatever the backend.

    python -m unittest tests.test_gui_panel_limit      # from the GHOST folder
"""
import os
from pathlib import Path
import sys
import threading
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path[:0] = [str(Path(__file__).resolve().parents[n]) for n in (1, 3)]       # ghost_backend and GRIM_Backend

try:
    from ghost_backend.ui import solver
except ImportError as error:
    raise unittest.SkipTest(f"The desktop interface is not installed: {error}")
from ghost_backend.execution.options import automatic_run
from ghost_backend.twod import solver as twod


def square(panels):
    """A metal square, 1 m wide, with so many panels in all."""
    corners = [(0., 0.), (0., 1.), (1., 1.), (1., 0.), (0., 0.)]
    sides = [dict(x1=a[0], y1=a[1], x2=b[0], y2=b[1]) for a, b in zip(corners, corners[1:])]
    return dict(title="square", ibcs=[], dielectrics=[], segments=[
        dict(name="skin", seg_type=2, properties=["2", str(panels//4), "0", "0", "0", "0"], point_pairs=sides)])


class PanelLimitTests(unittest.TestCase):
    def refusal(self, panels, scattering="monostatic", **options):
        """What the window reports for a solve with 1 GiB of free memory."""
        run = automatic_run(scattering)
        run["execution_options"].update(options)
        worker = solver._SolveWorker(
            square(panels), "", "", [1.], [0., 90.], "meters", {}, abort_event=threading.Event(),
            mesh_certification=False, scattering_mode=scattering, observation_angles=[0., 90.], **run)
        return self.reported(worker, lambda *message: message[0])

    def reported(self, worker, text):
        messages = []
        worker.error.connect(lambda *message: messages.append(text(*message)))
        worker.finished.connect(lambda *_: messages.append("solved"))
        with patch.object(twod, "_detect_available_gb", lambda: 1.):
            worker.run()
        return messages[0]

    def test_memory_decides(self):
        dense = dict(factorization="dense", mesh_strategy="global")
        for name, arguments in (("dense", dense), ("bistatic", dict(scattering="bistatic"))):
            with self.subTest(name):
                message = self.refusal(24_000, **arguments)
                self.assertIn("safe allocation limit is 0.90 GiB", message)
                self.assertRegex(message, r"Planned system: 24\d{3} DOFs")

    def test_boundary_densities(self):
        worker = solver._BoundaryDensityWorker(
            run_id=1, snapshot=square(24_000), source_path="", base_dir="", frequency_ghz=1., elevation_deg=0.,
            units="meters", snapshot_sha256="", input_sha256={}, abort_event=threading.Event())
        self.assertIn("safe allocation limit is 0.90 GiB", self.reported(worker, lambda run, message: message))

    def test_a_mesh_far_too_large_is_refused_early(self):
        self.assertIn("limit", self.refusal(120_000, factorization="dense", mesh_strategy="global"))


if __name__ == "__main__":
    unittest.main()
