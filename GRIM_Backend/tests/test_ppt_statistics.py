"""Check what the PPT tab tells the user about its data against the data itself."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.report import azimuth_3x2_geometry, render_plot_png
from GRIM_Backend.reports.statistics import (
    azimuth_coverage_warnings, build_statistical_specs, level_samples,
)
from GRIM_Backend.reports.workspace import DatasetCatalogEntry, PptWorkspace, _fit_azimuth_band

FULL = np.arange(-180.0, 181.0)
REAR = FULL[np.abs(FULL) >= 90]


def dataset(azimuths, power=None, frequencies=(10.0,), unit="deg"):
    azimuths = np.asarray(azimuths, dtype=float)
    if power is None:
        power = 0.01 * (1 + 0.5 * np.random.default_rng(1).random(len(azimuths)))
    power = np.repeat(np.asarray(power, dtype=float)[:, None, None, None], len(frequencies), axis=2)
    return RcsGrid(azimuths, [0.0], frequencies, ["VV"], rcs_power=power,
                   units={"azimuth": unit, "elevation": unit, "frequency": "GHz"})


def panel(kind, *grids):
    return build_statistical_specs([(f"D{i}", grid) for i, grid in enumerate(grids)],
                                   frequencies=[10.0], elevation=0.0, polarization="VV", kind=kind)[0]


class CoverageTests(unittest.TestCase):
    """Statistics must account for every direction they leave out."""

    def warning(self, *grids):
        return " ".join(azimuth_coverage_warnings([(f"D{i}", grid) for i, grid in enumerate(grids)]))

    def test_counts_directions_dropped_inside_the_shared_range(self):
        fine = np.round(np.arange(515) * 0.7 - 180, 6)
        text = self.warning(dataset(FULL), dataset(fine))
        used = len(np.intersect1d(FULL, fine))
        self.assertIn(f"only the {used} azimuths", text)
        # -180 and 180 are one direction, so the full circle has 360.
        self.assertIn(f"{360 - used} of 360 from 'D0'", text)
        self.assertIn(f"{len(fine) - used} of {len(fine)} from 'D1'", text)
        self.assertNotIn("Wrap", text)

    def test_partial_sweep_is_reported_with_its_gap(self):
        text = self.warning(dataset(FULL), dataset(REAR))
        self.assertIn("179 of 360 from 'D0'", text)
        self.assertNotIn("'D1'", text)
        self.assertNotIn("Wrap", text)
        self.assertEqual(panel("exceedance", dataset(FULL), dataset(REAR)).note,
                         "181 common azimuths, -180 to -90 and 90 to 180 deg.")

    def test_wrap_is_suggested_only_when_it_recovers_directions(self):
        text = self.warning(dataset(FULL), dataset(np.arange(361.0)))
        self.assertIn("only the 181 azimuths", text)
        self.assertIn("179 of 360 from 'D0', 179 of 360 from 'D1'", text)
        self.assertIn("Apply Wrap in the Plotting tab first to use 360.", text)

    def test_nothing_is_reported_when_nothing_is_left_out(self):
        self.assertEqual(self.warning(dataset(FULL), dataset(FULL)), "")
        self.assertEqual(self.warning(dataset(FULL), dataset(FULL[1:])), "")
        self.assertEqual(self.warning(dataset(REAR)), "")

    def test_radian_axes_count_the_same(self):
        text = self.warning(dataset(np.deg2rad(FULL), unit="rad"), dataset(np.deg2rad(REAR), unit="rad"))
        self.assertIn("179 of 360 from 'D0'", text)
        self.assertIn("-180 to -90 and 90 to 180 deg", text)

    def test_uneven_spacing_is_not_called_a_gap(self):
        uneven = np.r_[np.arange(0.0, 10.0, 0.1), np.arange(10.0, 91.0)]
        self.assertEqual(panel("cdf", dataset(uneven)).note, "181 common azimuths, 0 to 90 deg.")


class NoteLayoutTests(unittest.TestCase):
    """The longest note must stay inside its 3x2 panel and off the axis label."""

    def test_longest_notes_fit(self):
        power = 0.01 * np.ones(len(REAR))
        power[5], power[30:60] = np.nan, 0.0  # One whole 30 degree sector is zero.
        frame = azimuth_3x2_geometry().plot_frames[0]
        save = Figure.savefig
        for kind in ("exceedance", "cdf", "sector_stats"):
            spec = panel(kind, dataset(REAR, power))
            measured = []

            def measure(figure, *args, **options):
                figure.canvas.draw()
                renderer = figure.canvas.get_renderer()
                measured.append((figure.texts[0].get_window_extent(renderer), figure.bbox.frozen(),
                                 figure.axes[0].xaxis.label.get_window_extent(renderer),
                                 [tick.get_window_extent(renderer)
                                  for tick in figure.axes[0].get_xticklabels() if tick.get_text()],
                                 figure.texts[0].get_text()))
                return save(figure, *args, **options)

            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as folder, \
                    patch.object(Figure, "savefig", measure):
                render_plot_png(spec, Path(folder) / "panel.png",
                                width_points=frame.width, height_points=frame.height)
                (note, page, label, ticks, text), = measured
                self.assertIn("Invalid samples excluded.", text)
                self.assertIn("−∞ dB", text)
                self.assertGreaterEqual(note.x0, 0)
                self.assertGreaterEqual(note.y0, 0)
                self.assertLessEqual(note.x1, page.width)
                self.assertFalse(note.overlaps(label), (note, label))
                self.assertFalse(any(label.overlaps(tick) for tick in ticks), (label, ticks))


class WorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def workspace(self, *grids, kind=None):
        tab = PptWorkspace()
        self.addCleanup(tab.deleteLater)
        self.addCleanup(tab.dispose)
        tab.set_dataset_catalog([DatasetCatalogEntry(f"d{i}", f"D{i}", grid) for i, grid in enumerate(grids)])
        if kind:
            tab.set_plot_kind(kind)
        return tab

    def test_scale_warning_counts_samples_and_sectors(self):
        """100 of 360 samples share one floor level, which a distribution draws as a single point."""
        power = 0.01 * 10 ** (np.random.default_rng(1).normal(0, 3, 360) / 10)
        power[:100] = 1e-28
        for kind, counted in (("azimuth_rect", "100 of 360 plotted samples"), ("exceedance", "100 of 360 samples"),
                              ("sector_stats", "3 of 12 sectors")):
            with self.subTest(kind=kind):
                tab = self.workspace(dataset(np.arange(360.0), power), kind=kind)
                self.assertTrue(tab.build_preview(), tab.last_error)
                warnings = " ".join(tab._last_plan_warnings)
                self.assertIn(f"leaves out {counted} more than 60 dB", warnings)
                self.assertIn("lowest -280 dB", warnings)

    def test_distribution_curves_give_back_their_samples(self):
        power = 0.01 * 10 ** (np.random.default_rng(1).normal(0, 3, 360) / 10)
        power[:50], power[50:60], power[60:65] = 1e-28, 0.0, np.nan
        grid = dataset(np.arange(360.0), power)
        finite = np.sort(10 * np.log10(power[power > 0]))
        for kind in ("exceedance", "cdf"):
            with self.subTest(kind=kind):
                spec = panel(kind, grid)
                np.testing.assert_allclose(level_samples(spec, spec.series[0]), finite, atol=1e-4)
        tab = self.workspace(grid, kind="exceedance")
        self.assertTrue(tab.build_preview(), tab.last_error)
        self.assertIn("leaves out 50 of 345 samples", " ".join(tab._last_plan_warnings))

    def test_frequency_fallback_notice_ends_with_a_new_choice(self):
        tab = self.workspace(dataset(FULL, frequencies=(8.0, 9.0, 10.0, 11.0)),
                             dataset(FULL, frequencies=(2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 7.5)))
        tab.select_dataset_ids(["d0"])
        tab.select_frequencies([9.0, 11.0])
        tab.select_dataset_ids(["d1"])
        self.assertIn("Using the first 6 common frequencies", tab.selection_notice_label.text())
        for row in range(5):
            tab.frequency_list.item(row).setCheckState(Qt.CheckState.Unchecked)
        self.assertEqual(tab.selected_frequencies(), (7.0,))
        self.assertEqual(tab.selection_notice_label.text(),
                         "2 of 3 chosen frequencies are not in every selected dataset and are left out: 9, 11 GHz.")
        self.assertTrue(tab.build_preview(), tab.last_error)
        self.assertNotIn("Using the first", tab.axis_warning_label.text())
        tab.select_dataset_ids(["d0"])
        self.assertEqual(tab.selected_frequencies(), (9.0, 11.0))

    def test_remembered_azimuth_cut_follows_its_direction(self):
        tab = self.workspace(dataset(np.arange(360.0)), dataset(FULL[:-1]), kind="elevation")
        tab.select_dataset_ids(["d0"])
        tab.azimuth_combo.setCurrentIndex(270)
        tab.select_dataset_ids(["d1"])
        self.assertEqual(tab.azimuth_combo.currentData(), -90.0)
        self.assertIn("Azimuth 270 deg is written as -90 deg", tab.selection_notice_label.text())
        tab.select_dataset_ids(["d0"])
        self.assertEqual(tab.azimuth_combo.currentData(), 270.0)
        self.assertEqual(tab.selection_notice_label.text(), "")

    def test_band_across_the_seam_reports_directions_it_loses(self):
        tab = self.workspace(dataset(FULL), dataset(np.arange(181.0)), dataset(FULL[:-1]), kind="frequency")
        tab.select_dataset_ids(["d0"])
        mode = tab.frequency_azimuth_mode_combo
        mode.setCurrentIndex(mode.findData("band"))
        tab.azimuth_band_min_spin.setValue(175.0)
        tab.azimuth_band_max_spin.setValue(20.0)
        tab.select_dataset_ids(["d1"])
        self.assertIn("Directions outside 0 to 180 deg are left out", tab.selection_notice_label.text())
        tab.select_dataset_ids(["d2"])
        self.assertEqual(tab.selection_notice_label.text(), "")

    def test_band_on_a_full_circle_loses_nothing(self):
        self.assertEqual(_fit_azimuth_band((170.0, -170.0), (0.0, 359.0), step=1.0),
                         ((170.0, 190.0), "Azimuth band 170 to -170 deg is written as 170 to 190 deg "
                                          "on these datasets' axis."))
        self.assertEqual(_fit_azimuth_band((175.0, 20.0), (-180.0, 179.0), step=1.0), ((175.0, 20.0), ""))


if __name__ == "__main__":
    unittest.main()
