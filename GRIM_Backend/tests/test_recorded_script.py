"""Check in the real window that a recorded script gives GRIM's result, or says why it cannot."""
import os
import runpy
import tempfile
import unittest
from unittest.mock import patch
import warnings

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.io.csv import write_flat_csv
from GRIM_Backend.plotting.registry import HEADLESS_PLOT_MODES
from GRIM_Backend.ui import dataset_actions
from GRIM_Backend.ui.load_options import FrequencyUnitDialog
from test_plot_window import WindowTestCase, flat_dataset

YES = dataset_actions.QMessageBox.StandardButton.Yes


def level(grid):
    return float(np.abs(grid.rcs).max())


def steps(script):
    """The lines of a script after its header."""
    return [line for line in script.split("    raise\n", 1)[1].splitlines() if line]


class Recorded(WindowTestCase):
    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        self.clock = 1_700_000_000

    def write(self, level_db, name="body"):
        """Put a file in place as a solver does, a minute after the last one."""
        path = self.folder / f"{name}.grim"
        flat_dataset(level_db).save(str(path))
        self.clock += 60
        os.utime(path, (self.clock, self.clock))
        return path

    def load(self, path, **options):
        count = self.window.table.rowCount()
        self.window._handle_files_dropped([str(path)], load_options=options or None)
        self.assertTrue(self.wait(lambda: self.window.table.rowCount() > count))
        self.settle()
        return count

    def offset(self, row):
        """Raise a dataset by 1 dB, and return the new row."""
        self.select(row)
        with patch.object(dataset_actions.QInputDialog, "getDouble", return_value=(1.0, True)):
            self.window.btn_offset.click()
        self.settle()
        return self.window.table.rowCount() - 1

    def save(self, *rows, name=None):
        window = self.window
        for row in rows if name else ():
            window.table.item(row, 0).setText(name)
        plan = [(row, self.data(row), str(self.folder / f"{window.table.item(row, 0).text()}.grim")) for row in rows]
        with patch.object(dataset_actions.QMessageBox, "question", return_value=YES):
            window._save_dataset_plan(plan, dialog_title="Save")
        self.settle()
        self.assertIn("Saved", window.status.currentMessage())

    def data(self, row):
        return self.window.table.item(row, 0).data(dataset_actions.Qt.UserRole)

    def clear(self):
        self.window.python_recorder.clear()

    @property
    def steps(self):
        return steps(self.window.python_recorder.script)

    def run_script(self):
        """Run the script by itself; its variables and its warnings."""
        path = self.folder / "script.py"
        path.write_text(self.window.python_recorder.script, encoding="utf-8")
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            values = runpy.run_path(str(path), run_name="__main__")
        return values, [str(item.message) for item in caught]

    def assertStops(self, *words):
        with self.assertRaises(RuntimeError) as caught:
            self.run_script()
        for word in words:
            self.assertIn(word, str(caught.exception))


class ReplacedFiles(Recorded):
    def test_two_results_under_one_name(self):
        first = self.write(0.0)
        self.load(first)
        kept = first.read_bytes()
        self.write(-6.0)
        self.load(first)
        self.select(0, 1)
        self.window.btn_coherent_sub.click()
        self.settle()
        shown = level(self.data(2))
        self.assertAlmostEqual(shown, 1.0 - 10.0 ** (-6.0 / 20.0), places=6)
        self.assertStops("body.grim is not the file that GRIM loaded at this step", "Put the earlier file back")
        # With the earlier file under a name of its own, the script gives what GRIM showed.
        earlier = self.folder / "earlier.grim"
        earlier.write_bytes(kept)
        os.utime(earlier, (self.clock - 60, self.clock - 60))
        script = self.window.python_recorder.script
        path = self.folder / "changed.py"
        path.write_text(script.replace("body.grim", "earlier.grim", 2), encoding="utf-8")
        self.assertAlmostEqual(level(runpy.run_path(str(path))["dataset_3"]), shown, places=6)

    def test_a_file_that_was_replaced_before_the_script_starts(self):
        path = self.write(0.0)
        self.load(path)
        self.write(-6.0)
        self.clear()
        shown = level(self.data(self.offset(0)))
        self.assertAlmostEqual(shown, 10.0 ** (1.0 / 20.0), places=6)
        self.assertStops("It was replaced while the script was recorded")

    def test_a_new_result_under_the_name_later_is_used_with_a_warning(self):
        path = self.write(0.0)
        self.load(path)
        self.offset(0)
        values, said = self.run_script()
        self.assertEqual(said, [])
        self.assertAlmostEqual(level(values["dataset_2"]), 10.0 ** (1.0 / 20.0), places=6)
        self.write(-6.0)
        values, said = self.run_script()
        self.assertAlmostEqual(level(values["dataset_2"]), 10.0 ** (-5.0 / 20.0), places=6)
        self.assertEqual(len(said), 1)
        self.assertIn("The script works on the file as it is now", said[0])

    def test_a_result_saved_over_its_own_input(self):
        path = self.write(0.0)
        self.load(path)
        self.save(self.offset(0), name="body")
        saved = path.read_bytes()
        # A second offset on the saved result would give 2 dB.
        self.assertStops("body.grim is not the file that GRIM loaded at this step")
        self.assertEqual(path.read_bytes(), saved)
        # GRIM goes on with the file as it saved it.
        self.clear()
        self.offset(1)
        values, said = self.run_script()
        self.assertEqual(said, [])
        self.assertAlmostEqual(level(values["dataset_2"]), 10.0 ** (2.0 / 20.0), places=6)

    def test_an_unchanged_dataset_saved_over_its_file(self):
        path = self.write(0.0)
        self.load(path)
        self.save(0, self.offset(0))
        for _ in range(2):
            values, said = self.run_script()
            self.assertEqual(said, [])
            self.assertAlmostEqual(level(values["dataset_2"]), 10.0 ** (1.0 / 20.0), places=6)

    def test_an_unchanged_dataset_saved_over_its_file_and_then_a_changed_one(self):
        path = self.write(0.0)
        self.load(path)
        self.save(0)
        self.save(self.offset(0), name="body")
        saved = path.read_bytes()
        # Each run would raise the file by another 1 dB.
        self.assertStops("body.grim is not the file that GRIM loaded at this step")
        self.assertEqual(path.read_bytes(), saved)

    def test_a_save_that_no_step_makes_after_one_that_a_step_makes(self):
        self.load(self.write(0.0))
        changed = self.offset(0)
        self.clear()
        self.save(0, name="result")
        self.run_script()
        self.save(changed, name="result")
        path = self.folder / "result.grim"
        saved = path.read_bytes()
        self.assertStops("GRIM saved another dataset to", "result.grim after this one", "would overwrite it")
        self.assertEqual(path.read_bytes(), saved)

    def test_a_file_that_the_script_saves_itself(self):
        self.load(self.write(0.0))
        self.save(self.offset(0), name="result")
        path = self.folder / "result.grim"
        self.load(path)
        self.offset(2)
        for _ in range(2):
            values, said = self.run_script()
            self.assertEqual(said, [])
            self.assertAlmostEqual(level(values["dataset_4"]), 10.0 ** (2.0 / 20.0), places=6)

    def test_a_saved_file_that_a_solver_replaces(self):
        self.load(self.write(0.0))
        self.save(self.offset(0), name="result")
        path = self.write(-6.0, "result")
        self.load(path)
        self.offset(2)
        solved = path.read_bytes()
        self.assertStops("result.grim was replaced after GRIM saved it here")
        self.assertEqual(path.read_bytes(), solved)


class LoadOptions(Recorded):
    def test_the_frequency_unit_after_clear(self):
        path = self.folder / "old.csv"
        lines = ["azimuth,elevation,frequency,polarization,magnitude_power_linear,phase_deg"]
        lines += [f"{azimuth},0,{frequency},VV,1,0" for azimuth in range(3) for frequency in (400, 450, 500)]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        with (patch.object(FrequencyUnitDialog, "exec", lambda dialog: dataset_actions.QDialog.Accepted),
              patch.object(FrequencyUnitDialog, "selected_unit", lambda dialog: "MHz")):
            self.load(path)
        self.clear()
        row = self.offset(0)
        self.assertEqual(self.data(row).units["frequency"], "MHz")
        values, said = self.run_script()
        self.assertEqual(said, [])
        self.assertEqual(values["dataset_2"].units["frequency"], "MHz")

    def test_every_other_option_after_clear(self):
        # On Windows, a cached file can't be removed as long as a dataset uses it.
        cache = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(cache.cleanup)
        selection = {"azimuth": (-5.0, 5.0)}
        row = self.load(self.write(0.0), storage="disk", cache_dir=cache.name, max_output_bytes=10**8,
                        selection=selection)
        loaded = [line for line in self.steps if "load_dataset(" in line]
        self.assertIn("storage='disk'", loaded[0])
        self.clear()
        self.offset(row)
        self.assertEqual([line for line in self.steps if "load_dataset(" in line], loaded)
        values, said = self.run_script()
        self.assertEqual(said, [])
        self.assertEqual(len(values["dataset_2"].azimuths), len(self.data(row).azimuths))
        self.assertLess(len(self.data(row).azimuths), 21)

    def test_an_edited_dataset_is_no_longer_its_file(self):
        row = self.load(self.write(0.0))
        self.select(row)
        self.window._populate_params(self.data(row))
        self.window.list_freq.item(0).setText("7.5")
        self.settle()
        self.assertEqual(list(self.data(row).frequencies), [7.5, 9.0])
        self.assertEqual(list(self.run_script()[0]["dataset_2"].frequencies), [7.5, 9.0])
        self.clear()
        self.offset(row)
        self.assertFalse([line for line in self.steps if "load_dataset(" in line])
        self.assertIn("body has no replayable source", self.window.python_recorder.script)


class LeftOut(Recorded):
    def test_exports_are_named(self):
        window, folder = self.window, self.folder
        for name in ("body", "other"):
            path = folder / f"{name}.grim"
            RcsGrid(np.arange(-10.0, 11.0), [0.0], np.linspace(8.0, 12.0, 41), ["HH"],
                    rcs=np.ones((21, 1, 41, 1), complex),
                    units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}).save(str(path))
            self.load(path)
        exports = folder / "exports"
        exports.mkdir()

        class Csv(dataset_actions.ExportCsvDialog):
            def exec(self):
                return dataset_actions.QDialog.Accepted
        dialogs = dataset_actions.QFileDialog
        with (patch.object(dialogs, "getExistingDirectory", return_value=str(exports)),
              patch.object(dataset_actions.QInputDialog, "getItem", lambda *a: (a[3][0], True)),
              patch.object(dataset_actions, "ExportCsvDialog", Csv)):
            for kind, export in (("PIO", window._export_pio_selected), ("PTM", window._export_ptm_selected),
                                 ("CSV", window._export_csv_selected)):
                path = folder / f"single.{kind.lower()}"
                with self.subTest(kind=kind), patch.object(dialogs, "getSaveFileName", return_value=(str(path), "")):
                    self.clear()
                    self.select(0)
                    export()
                    self.settle()
                    self.assertTrue(path.is_file(), window.status.currentMessage())
                    self.select(0, 1)
                    export()
                    self.settle()
                    self.assertEqual(self.steps, [
                        f"# Export as {kind} was not recorded: {path.resolve()}.",
                        f"# Export as {kind} was not recorded: 2 files in {exports.resolve()}."])

    def test_an_export_over_a_loaded_table(self):
        table = self.folder / "body.csv"
        for path, options in ((table, {}), (self.folder, {"files": 2})):
            with self.subTest(**options):
                write_flat_csv(flat_dataset(0.0), table, include_phase=True)
                changed = self.offset(self.load(table))
                self.run_script()
                write_flat_csv(self.data(changed), table, include_phase=True)
                self.window._record_dataset_export("CSV", str(path), **options)
                self.assertStops("body.csv is not the file that GRIM loaded at this step")
                self.clear()

    def test_limits_that_every_plot_chooses_itself(self):
        window = self.window
        azimuth, frequency = np.arange(-20.0, 21.0), np.linspace(8.0, 12.0, 21)
        turn = 40.0 * np.radians(azimuth)[:, None, None, None] * frequency[:, None]
        for name, part in (("a", 0.5), ("b", 0.8)):
            self.add(RcsGrid(azimuth, [-1.0, 0.0, 1.0], frequency, ["HH"],
                             rcs=np.repeat(np.exp(1j * turn) + part, 3, axis=1),
                             units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"}), name)
        waited = set()

        def plot(name):
            if name.startswith("isar"):
                window._plot_isar_image(composite=name == "isar_composite")
            else:
                getattr(window, f"_plot_{name}")()
        for threshold in (100_000, 0):  # at once, and prepared in the background
            window._plot_async_threshold = threshold
            for name in sorted(HEADLESS_PLOT_MODES):
                with self.subTest(plot=name, threshold=threshold):
                    window._show_plot_workspace("isar" if name.startswith("isar") else "plotting")
                    self.select(*range(2 if name == "delta_map" else 1))
                    for listing in (window.list_pol, window.list_elev, window.list_freq, window.list_az):
                        listing.selectAll()
                    if name not in ("elevation_sweep", "delta_map"):
                        window.list_elev.clearSelection()
                        window.list_elev.item(1).setSelected(True)
                    plot(name)
                    self.settle()
                    self.assertEqual((window.last_plot_mode, window._unfitted_limits_text()), (name, ""))
                    window.spin_plot_ymax.setValue(window.spin_plot_ymax.value() + 1.0)
                    self.assertRegex(window._unfitted_limits_text(), "^y from ")
                    # A plot that is still being prepared leaves the one on the canvas as it is.
                    window._fit_both()
                    plot(name)
                    if getattr(window, "_ordinary_plot_pending", False):
                        waited.add(name)
                    self.assertEqual(window._unfitted_limits_text(), "")
                    self.settle()
        self.assertLessEqual({"cdf", "delta_map", "waterfall"}, waited)

    def test_axis_limits(self):
        window = self.window
        self.load(self.write(0.0))
        self.select(0)
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()

        def export():
            window.python_recorder.clear()
            with patch.object(dataset_actions.QFileDialog, "getSaveFileName",
                              return_value=(str(self.folder / "plot.png"), "")):
                window._export_plot()
            return [line for line in self.steps if "axis limits" in line]
        for plot in ("azimuth_rect", "azimuth_polar"):
            with self.subTest(plot=plot):
                self.click(plot)
                self.assertEqual(export(), [])
                window.spin_plot_ymin.setValue(-25.0)
                window.spin_plot_ymax.setValue(5.0)
                told = "# The axis limits were not recorded: GRIM's file shows y from -25 to 5."
                self.assertEqual(export(), [told])
                self.run_script()
                window._fit_both()
                self.assertEqual(export(), [])
        # Without Auto Scale the typed limits stay for the next plot, which is no fit even if they are those of the last.
        self.click("azimuth_rect")
        self.click("auto_scale")
        self.click("azimuth_rect")
        self.assertRegex(export()[0], "shows x from -.* to .* and y from -.* to .*")


if __name__ == "__main__":
    unittest.main()
