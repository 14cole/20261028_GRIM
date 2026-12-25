"""Check that an image in the ISAR tab gets its own color scale, unless the user set the limits."""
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
        self.assertTrue(self.wait(lambda: " updated" in window.status.currentMessage()), window.status.currentMessage())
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

    def range_image(self):
        """The levels of Azimuth vs. Downrange, and its color limits."""
        self.draw("az_vs_range")
        mesh, = self.window._current_isar_image_meshes()
        values = np.asarray(getattr(mesh, "native_values", mesh.get_array()))
        return (float(np.nanmin(values)), float(np.nanmax(values))), mesh.get_clim()

    def test_azimuth_vs_downrange_does_not_take_the_scale_of_an_image(self):
        window = self.window
        for scale in (0, 1):
            with self.subTest(scale=window.combo_plot_scale.itemText(scale)):
                window.combo_plot_scale.setCurrentIndex(scale)
                _peak, limits = self.plot(0)
                for _again in range(2):
                    (lowest, highest), shown = self.range_image()
                    own = lowest if scale else max(lowest, highest - 60.0), highest
                    np.testing.assert_allclose(shown, own, rtol=1e-6)
                    # The boxes say that the limits are automatic.
                    self.assertGreaterEqual(window.spin_plot_zmin.value(), window.spin_plot_zmax.value())
                window.chk_colorbar_shared.toggle()
                self.settle()
                mesh, = window._current_isar_image_meshes()
                np.testing.assert_allclose(mesh.get_clim(), own, rtol=1e-6)
                # The image has its scale again, also for a part of the dataset.
                window.list_freq.clearSelection()
                for row in range(10):
                    window.list_freq.item(row).setSelected(True)
                self.draw()
                np.testing.assert_allclose(self.limits(), limits, atol=1e-6)
                self.range_image()
                peak, limits = self.plot(1)
                self.assertAlmostEqual(limits[1] / peak, 1.0, places=6)

    def test_azimuth_vs_downrange_of_two_datasets(self):
        window = self.window
        self.plot(0)
        self.select(0, 1)
        for shared in (True, False, True):
            window.chk_colorbar_shared.setChecked(shared)
            for draw_again in (False, True):
                with self.subTest(shared=shared, draw_again=draw_again):
                    if draw_again or window.last_plot_mode != "az_vs_range":
                        self.draw("az_vs_range")
                    self.settle()
                    meshes = window._current_isar_image_meshes()
                    levels = np.array([(np.nanmin(values), np.nanmax(values)) for values in (
                        getattr(mesh, "native_values", mesh.get_array()) for mesh in meshes)])
                    np.testing.assert_allclose(levels[1] - levels[0], 20.0, atol=1e-3)
                    if shared:
                        levels[:] = levels[:, 0].min(), levels[:, 1].max()
                    for mesh, (lowest, highest) in zip(meshes, levels):
                        np.testing.assert_allclose(mesh.get_clim(), (max(lowest, highest - 60.0), highest), atol=1e-4)

    def test_azimuth_vs_downrange_keeps_limits_that_the_user_set(self):
        window = self.window
        peak, _limits = self.plot(0)
        window.spin_plot_zmax.setValue(peak + 10.0)
        entered = self.limits()
        self.assertEqual(self.range_image()[1], entered)
        self.assertEqual(self.plot(1)[1], entered)
        # Limits that were set in this plot are the user's for the images, too.
        window.spin_plot_zmin.setValue(0.0)
        window.spin_plot_zmax.setValue(0.0)
        self.plot(0)
        (_lowest, highest), _shown = self.range_image()
        window.spin_isar_peak_drop.setValue(25.0)
        window.btn_isar_peak_scale.click()
        mesh, = window._current_isar_image_meshes()
        np.testing.assert_allclose(mesh.get_clim(), (highest - 25.0, highest), atol=1e-6)
        chosen = mesh.get_clim()
        self.assertEqual(self.range_image()[1], chosen)

    def test_a_linear_scale(self):
        window = self.window
        window.combo_plot_scale.setCurrentIndex(1)
        for row in (0, 1):
            peak, limits = self.plot(row)
            self.assertAlmostEqual(limits[1] / peak, 1.0, places=6)


if __name__ == "__main__":
    unittest.main()
