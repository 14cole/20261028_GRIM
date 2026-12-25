"""Check that an ISAR image of a new dataset gets its own color scale, unless the user set the limits."""
import unittest

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from test_plot_window import WindowTestCase

AZIMUTH, FREQUENCY = np.arange(-20.0, 21.0, 2.0), np.linspace(8.0, 12.0, 21)
FIELD = np.random.default_rng(1).normal(size=(21, 1, 21, 1, 2)) @ [1.0, 1.0j]


def dataset(factor):
    return RcsGrid(AZIMUTH, [0.0], FREQUENCY, ["HH"], rcs=factor * FIELD,
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})


class ColorScale(WindowTestCase):
    def setUp(self):
        super().setUp()
        self.set_auto_plot(False)
        self.window._show_plot_workspace("isar")
        self.add(dataset(1.0), "weak")
        self.add(dataset(10.0), "20 dB stronger")

    def plot(self, *rows, name="isar_image"):
        """The highest level of the image, and its color limits."""
        window = self.window
        self.select(*rows)
        for listing in (window.list_az, window.list_freq, window.list_pol, window.list_elev):
            listing.selectAll()
        self.draw(name)
        return self.peak(), self.limits()

    def draw(self, name="isar_image"):
        window = self.window
        window.status.showMessage("")
        window._plot_controls_by_tab["isar"][name].click()
        self.assertTrue(self.wait(lambda: "image updated" in window.status.currentMessage()), window.status.currentMessage())
        self.settle()
        self.assertEqual(window.last_plot_mode, name)

    def peak(self):
        return max(float(np.nanmax(getattr(mesh, "native_values", mesh.get_array())))
                   for mesh in self.window._current_isar_image_meshes())

    def limits(self):
        """The limits of the images, which the boxes have to show."""
        limits = {mesh.get_clim() for mesh in self.window._current_isar_image_meshes()}
        self.assertEqual(len(limits), 1)
        limits, = limits
        np.testing.assert_allclose(limits, (self.window.spin_plot_zmin.value(), self.window.spin_plot_zmax.value()), atol=1e-6)
        return limits

    def test_a_new_dataset_or_plot_gets_its_own_scale(self):
        peaks = []
        for rows, name in (((0,), "isar_image"), ((1,), "isar_image"), ((0,), "isar_composite"), ((1,), "isar_composite"),
                           ((0, 1), "isar_image"), ((0,), "isar_image")):
            with self.subTest(rows=rows, plot=name):
                peak, limits = self.plot(*rows, name=name)
                np.testing.assert_allclose(limits, (peak - 60.0, peak), atol=1e-6)
                peaks.append(peak)
        np.testing.assert_allclose(np.diff(peaks)[[0, 2, 4]], (20.0, 20.0, -20.0), atol=0.1)

    def test_limits_that_the_user_set_stay(self):
        window = self.window
        peak, _limits = self.plot(0)
        window.spin_plot_zmax.setValue(peak + 10.0)
        entered = self.limits()
        for row, name in ((1, "isar_image"), (0, "isar_composite"), (0, "isar_image")):
            self.assertEqual(self.plot(row, name=name)[1], entered)
        window.spin_isar_peak_drop.setValue(25.0)
        window.btn_isar_peak_scale.click()
        chosen = self.limits()
        np.testing.assert_allclose(chosen, (peak - 25.0, peak), atol=1e-6)
        self.assertEqual(self.plot(1)[1], chosen)
        # Equal limits mean automatic ones.
        window.spin_plot_zmin.setValue(0.0)
        window.spin_plot_zmax.setValue(0.0)
        peak, limits = self.plot(0)
        np.testing.assert_allclose(limits, (peak - 60.0, peak), atol=1e-6)

    def test_limits_that_miss_the_image_are_replaced(self):
        self.plot(0)
        self.window.spin_plot_zmin.setValue(200.0)
        self.window.spin_plot_zmax.setValue(300.0)
        peak, limits = self.plot(1)
        np.testing.assert_allclose(limits, (peak - 60.0, peak), atol=1e-6)

    def test_the_same_dataset_keeps_its_scale(self):
        # Images of parts of one dataset can be compared.
        _peak, limits = self.plot(0)
        self.window.list_freq.clearSelection()
        for row in range(10):
            self.window.list_freq.item(row).setSelected(True)
        self.draw()
        self.assertNotAlmostEqual(self.peak(), limits[1], places=2)
        np.testing.assert_allclose(self.limits(), limits, atol=1e-6)

    def test_a_linear_scale(self):
        window = self.window
        window.combo_plot_scale.setCurrentIndex(1)
        for row in (0, 1):
            peak, limits = self.plot(row)
            self.assertAlmostEqual(limits[1] / peak, 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
