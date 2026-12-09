"""Retain only plot coordinates in the GUI while preserving complex exports."""
import gc
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
import weakref

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np

from ghost_backend.execution.recovery import DiskSamples
from ghost_backend.io.grim import C0
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.twod.samples import SampleTable
from ghost_backend.ui.solver import SolverTab, _planned_export_paths, _result_summary

FIELDS = ("frequency_ghz", "theta_inc_deg", "theta_scat_deg", "rcs_linear", "rcs_amp_real", "rcs_amp_imag")


def channel(frequency, incidence, angles, pol):
    angles = np.asarray(angles)
    sign = 1 if pol == "VV" else -1
    real = np.full(len(angles), sign * frequency)
    imag = sign * np.where(angles >= 0, 3.5, -2.5) + incidence / 360
    width = (real**2 + imag**2) * C0 / (8 * np.pi * frequency * 1e9)
    return np.column_stack((np.full(len(angles), frequency), np.full(len(angles), incidence),
                            angles, width, real, imag))


def result(channels, mode):
    return dict(samples=channels["VV"], co_solved_samples=channels, scattering_mode=mode,
                polarizations=["VV", "HH"], polarization_mapping={"VV": "TE", "HH": "TM"})


def as_tables(channels, mode):
    return result({pol: SampleTable(data, fields=FIELDS) for pol, data in channels.items()}, mode)


class ResultCurvesTest(unittest.TestCase):
    def test_bistatic_series_and_signed_raw_fields_at_each_incidence(self):
        frequencies, cuts, angles = (3., 1.), (25., -15.), np.array((90., -90., 0.))
        data = {pol: np.vstack([channel(f, cut, angles, pol) for f in frequencies for cut in cuts])
                for pol in ("VV", "HH")}
        solved = as_tables(data, "bistatic")
        view = SimpleNamespace(_plot_source=None)
        SolverTab._prepare_result_plot(view, solved)
        self.assertIn("2 incidence angle(s)", _result_summary(solved, view._result_axes))
        for f in frequencies:
            self.assertEqual(list(view._result_curves[f]), [(f, cut, pol) for pol in ("HH", "VV") for cut in sorted(cuts)])
            for key, (x, y) in view._result_curves[f].items():
                np.testing.assert_array_equal(x, np.sort(angles))
                np.testing.assert_allclose(y, 10*np.log10(channel(f, key[1], x, key[2])[:, 3] * 2*np.pi*f*1e9/C0))
        with TemporaryDirectory() as tmp:
            output = str(Path(tmp) / "field.grim")
            expected = _planned_export_paths(solved, output, view._result_axes)
            paths = export_solver_result(solved, output)
            self.assertEqual(paths, expected)
            for path, cut in zip(paths, sorted(cuts)):
                with np.load(path, allow_pickle=False) as archived:
                    fields = archived["rcs_complex"]
                    for fi, f in enumerate(archived["frequencies"]):
                        for pi, pol in enumerate(archived["polarizations"]):
                            columns = channel(f, cut, archived["azimuths"], pol)
                            np.testing.assert_array_equal(fields[:, 0, fi, pi], columns[:, 4] + 1j * columns[:, 5])

    def test_large_disk_display_reads_once_and_preserves_entire_raw_export(self):
        freqs = (3., 1.)
        angles = np.arange(-135000., 135000.)
        reads, previous = [], []
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            def load(f):
                gc.collect()
                self.assertTrue(all(ref() is None for ref in previous))
                previous.clear()
                reads.append(f)
                with np.load(tmp / f"{f}.npz") as archive:
                    arrays = {pol: archive[pol] for pol in ("VV", "HH")}
                previous.extend(weakref.ref(a) for a in arrays.values())
                return as_tables(arrays, "monostatic")
            for f in freqs:
                np.savez(tmp / f"{f}.npz", **{p:channel(f, 0, angles, p) for p in ("VV", "HH")})
            reader = SimpleNamespace(run=SimpleNamespace(load=load))
            samples = DiskSamples(reader, freqs, {f:{"samples":len(angles)} for f in freqs})
            view = SimpleNamespace(_plot_source=None)
            solved = {"samples":samples}
            SolverTab._prepare_result_plot(view, solved)
            SolverTab._prepare_result_plot(view, solved)
            self.assertIn("270000 cut angle(s)", _result_summary(solved, view._result_axes))
            self.assertEqual(reads, list(freqs))
            gc.collect()
            self.assertTrue(all(ref() is None for ref in previous))
            arrays = {p:np.vstack([channel(f, 0, angles, p) for f in freqs]) for p in ("VV", "HH")}
            saved, = export_solver_result(as_tables(arrays, "monostatic"), str(tmp / "sweep.grim"))
            with np.load(saved, allow_pickle=False) as archive:
                fields = archive["rcs_complex"]
                self.assertGreater(fields.nbytes, 16*1024**2)
                for fi, f in enumerate(archive["frequencies"]):
                    for pi, pol in enumerate(archive["polarizations"]):
                        expected = channel(f, 0, angles, pol)
                        np.testing.assert_array_equal(fields[:, 0, fi, pi].real, expected[:, 4])
                        np.testing.assert_array_equal(fields[:, 0, fi, pi].imag, expected[:, 5])


if __name__ == "__main__":
    unittest.main()
