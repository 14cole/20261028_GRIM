"""Check that ISAR plots show and state no more of the scene than the samples support."""
import re
import unittest

import numpy as np
from PySide6.QtCore import Qt

from GRIM_Backend.plotting.modes.isar_mode import form_isar, supported_half_extents
from GRIM_Backend.scripting.plotting import plot_datasets
from GRIM_Backend.tests.test_isar_formation import C0, dataset
from test_plot_window import WindowTestCase

POINT = ((0.0, 0.0, 1.0),)
WIDE_BAND = np.linspace(8.0e9, 12.0e9, 61)
NARROW_BAND = np.linspace(9.5e9, 10.5e9, 61)


class SupportedArea(unittest.TestCase):
    def test_the_acquired_steps_count(self):
        azimuth, frequency = np.arange(-10.0, 10.05, 0.1), WIDE_BAND
        expected = C0 / (4.0 * 12.0e9 * np.deg2rad(0.1)), C0 / (4.0 * np.diff(frequency).mean())
        gap = np.abs(azimuth) > 3.0
        for name, axes, factor in (
                ("full", (azimuth, frequency), 1.0), ("missing sector", (azimuth[gap], frequency), 1.0),
                ("missing band", (azimuth, np.delete(frequency, np.s_[20:40])), 1.0),
                ("repeated and unsorted", (np.r_[azimuth[::-1], azimuth[3]], frequency), 1.0),
                ("elevation", (azimuth, frequency, 60.0), 2.0)):
            with self.subTest(name):
                np.testing.assert_allclose(supported_half_extents(*axes), np.multiply(expected, factor), rtol=1e-6)

    def test_a_point_is_right_inside_the_stated_limit_and_doubled_outside(self):
        azimuth, frequency = np.linspace(-5.0, 5.0, 101), WIDE_BAND
        for reconstruction in ("fft", "accurate"):
            for fraction, inside in ((0.85, True), (1.25, False)):
                with self.subTest(reconstruction, fraction=fraction):
                    x = fraction * supported_half_extents(azimuth, frequency)[0]
                    band, = form_isar(dataset(azimuth, frequency, ((x, 0.0, 1.0),)), reconstruction=reconstruction,
                                      aperture_mode="coherent", length_unit="m")[0]
                    here = np.abs(band["x_range"] - x) < 0.3
                    level = 20.0 * np.log10(np.maximum(band["magnitude"], 1e-9))
                    self.assertEqual(level[here].max() > -1.5, inside)
                    self.assertEqual(level[band["x_range"] < 0.0].max() < -30.0, inside)


class ShownArea(WindowTestCase):
    CASES = (("Accurate, wide band", "isar_image", "accurate", np.linspace(-5.0, 5.0, 101), WIDE_BAND, None),
             ("Fast, wide band", "isar_image", "fft", np.linspace(-5.0, 5.0, 101), WIDE_BAND, None),
             ("finer azimuth grid", "isar_image", "accurate", np.linspace(-5.0, 5.0, 51), NARROW_BAND, 0.05),
             ("wide aperture", "isar_image", "accurate", np.linspace(-20.0, 20.0, 401), NARROW_BAND, None),
             ("Composite", "isar_composite", "accurate", np.linspace(-10.0, 10.0, 201), WIDE_BAND, None))

    def draw(self, button, reconstruction, grid_step=None, scene=None):
        window = self.window
        method = window.combo_isar_recon
        method.setCurrentIndex(method.findText({"fft": "Fast", "accurate": "Accurate"}[reconstruction], Qt.MatchStartsWith))
        window.combo_isar_units.setCurrentText("m")
        window.chk_isar_az_interp.setChecked(grid_step is not None)
        if grid_step is not None:
            window.spin_isar_az_step.setValue(grid_step)
        options = window.isar_advanced
        options.scene.setChecked(scene is not None)
        for spin, value in zip((options.x_half, options.y_half), scene or ()):
            spin.setValue(value)
        window.status.showMessage("")
        window._plot_controls_by_tab["isar"][button].click()
        self.assertTrue(self.wait(lambda: "image updated" in window.status.currentMessage()), window.status.currentMessage())
        self.settle()
        return window._isar_meshes[0]

    def test_the_window_and_a_script(self):
        self.set_auto_plot(False)
        for row, (name, button, reconstruction, azimuth, frequency, grid_step) in enumerate(self.CASES):
            with self.subTest(name):
                data = dataset(azimuth, frequency, POINT)
                self.add(data, name)
                self.select(row)
                for listing in (self.window.list_az, self.window.list_freq, self.window.list_pol, self.window.list_elev):
                    listing.selectAll()
                if grid_step:
                    self.window.spin_isar_az_min.setValue(azimuth[0])
                    self.window.spin_isar_az_max.setValue(azimuth[-1])
                supported = supported_half_extents(azimuth, frequency)
                if button == "isar_composite":  # The outermost looks point about 5 degrees away.
                    turn = np.deg2rad(5.0)
                    supported = (supported[0] * np.cos(turn) + supported[1] * np.sin(turn),
                                 supported[0] * np.sin(turn) + supported[1] * np.cos(turn))
                mesh = self.draw(button, reconstruction, grid_step)
                axes = mesh.axes
                limits = [*axes.get_xlim(), *axes.get_ylim()]
                whole = [round(value, 6) for value in mesh.native_extent]
                np.testing.assert_allclose(np.abs(limits), np.repeat(supported, 2), rtol=0.03)
                self.assertGreater(whole[1], 1.03 * supported[0])
                stated = re.search(r"unambiguous \|x\|≤([\d.]+), \|r\|≤([\d.]+)", self.window.status.currentMessage())
                if button == "isar_image":
                    np.testing.assert_allclose([float(value) for value in stated.groups()], supported, rtol=0.01)
                if grid_step is None:
                    figure = plot_datasets(
                        [(name, data)], mode=button, azimuths=azimuth, frequencies=frequency, elevations=[0.0],
                        polarization="VV", isar_options={"reconstruction": reconstruction, "length_unit": "m"})
                    drawn = figure.axes[0]
                    np.testing.assert_allclose([*drawn.get_xlim(), *drawn.get_ylim()], limits, rtol=1e-3)
                # Fit returns to this view from any other one, and the rest of the image is still there.
                window = self.window
                for half_width in (0.2, whole[1]):
                    window.spin_plot_xmin.setValue(-half_width)
                    window.spin_plot_xmax.setValue(half_width)
                    window.plot_canvas.draw()
                    np.testing.assert_allclose(axes.get_xlim(), (-half_width, half_width), rtol=1e-3)
                    window._fit_both()
                    np.testing.assert_allclose([*axes.get_xlim(), *axes.get_ylim()], limits, rtol=1e-6)
                # An entered scene is shown as entered.
                if button == "isar_image":
                    mesh = self.draw(button, reconstruction, grid_step, scene=(1.1 * supported[0], 1.0))
                    self.assertGreater(mesh.axes.get_xlim()[1], 1.05 * supported[0])


if __name__ == "__main__":
    unittest.main()
