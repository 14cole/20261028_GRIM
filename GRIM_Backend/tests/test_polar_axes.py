"""Check that curves on polar plots stand at their levels, whatever happens to the scale."""
from pathlib import Path
import unittest
from unittest.mock import patch

from matplotlib.backend_bases import MouseEvent
from matplotlib.figure import Figure
import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import report
from GRIM_Backend.scripting.plotting import plot_datasets
from test_plot_window import WindowTestCase

AZIMUTH = np.arange(-180.0, 180.0, 1.0)


def dataset(*levels, azimuth=AZIMUTH):
    """One frequency for each of the levels in dBsm, which are one number or one for each azimuth."""
    power = 10 ** (np.stack([np.broadcast_to(level, azimuth.shape) for level in levels], axis=-1) / 10)
    return RcsGrid(azimuth, [0.0], 8.0 + np.arange(len(levels)), ["VV"], rcs_power=power[:, None, :, None],
                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})


def ring(level, lowest):
    """The same level all around, and the lowest one, which sets the scale, at -90 and 90 deg."""
    return np.where(abs(AZIMUTH) == 90.0, lowest, level)


def ink(artist):
    """The azimuths and levels at which the artist is drawn, read off the picture.

    The legend covers none of them from 105 to 165 deg.
    """
    figure, axes = artist.get_figure(), artist.axes

    def picture():
        figure.canvas.draw()
        return np.asarray(figure.canvas.buffer_rgba())[..., :3].astype(int)
    shown = picture()
    artist.set_visible(False)
    changed = abs(shown - picture()).max(axis=2) > 15
    artist.set_visible(True)
    rows, columns = np.nonzero(changed)
    box = axes.bbox
    x, y = columns + 0.5 - (box.x0 + box.x1) / 2, len(shown) - rows - 0.5 - (box.y0 + box.y1) / 2
    low, high = axes.get_ylim()
    return np.degrees(np.arctan2(x, y)), low + (high - low) * np.hypot(x, y) / (box.width / 2)


class Window(WindowTestCase):
    def plot(self, *rows):
        self.set_auto_plot(False)
        self.select(*rows)
        window = self.window
        for listing in (window.list_pol, window.list_elev, window.list_freq, window.list_az):
            listing.selectAll()
        self.settle()
        self.click("azimuth_polar")

    def scale(self, low, high):
        self.window.spin_plot_ymax.setValue(high)
        self.window.spin_plot_ymin.setValue(low)
        self.settle()

    def levels(self, artist, first=105.0, last=165.0):
        azimuth, level = ink(artist)
        return level[(azimuth > first) & (azimuth < last)]

    def pixel(self):
        """Two pixels, in dB."""
        axes = self.window.plot_ax
        return 2 * abs(np.diff(axes.get_ylim())[0]) / (axes.bbox.width / 2)

    def assertCurvesStand(self, count=1):
        curves = [line for line in self.window.plot_ax.lines if len(line.get_xdata()) >= len(AZIMUTH)]
        self.assertEqual(len(curves), count)
        for line in curves:
            self.assertAlmostEqual(np.median(self.levels(line)), np.median(line.get_ydata()), delta=self.pixel())

    def wheel(self, steps):
        canvas, axes = self.window.plot_canvas, self.window.plot_ax
        for _step in range(abs(steps)):
            canvas.callbacks.process("scroll_event", MouseEvent(
                "scroll_event", canvas, *axes.transAxes.transform((0.6, 0.6)), step=np.sign(steps)))
        self.settle()

    def test_a_curve_stays_at_its_level_when_the_scale_changes(self):
        self.add(dataset(np.where(AZIMUTH == 90.0, 0.0, ring(-25.0, -40.0))), "ring")
        self.plot(0)
        self.assertCurvesStand()
        for name, change in (
                ("a higher smallest level", lambda: self.scale(-30.0, 0.0)),
                ("a lower one", lambda: self.scale(-60.0, 10.0)),
                ("wheel in", lambda: self.wheel(2)), ("wheel out", lambda: self.wheel(-4)),
                ("Fit Y", self.window._fit_y), ("inverted", lambda: self.scale(20.0, -60.0))):
            with self.subTest(name):
                before = self.window.plot_ax.get_ylim()
                change()
                self.assertNotEqual(self.window.plot_ax.get_ylim()[0], before[0])
                self.assertCurvesStand()

    def test_a_held_curve_stays_at_its_level_beside_a_deeper_one(self):
        self.add(dataset(ring(-25.0, -40.0)), "first")
        self.add(dataset(ring(-12.0, -65.0)), "deeper")
        self.plot(0)
        self.window.btn_hold.setChecked(True)
        self.plot(1)
        self.assertCurvesStand(2)
        self.window._fit_y()
        self.assertCurvesStand(2)

    def test_a_percentile_band_stays_at_its_levels(self):
        """A smallest level within the band cuts it off at the center."""
        self.add(dataset(*(ring(level, -50.0) for level in (-30.0, -25.0, -20.0, -15.0, -10.0))), "sweep")
        self.window._plot_controls_by_tab["plotting"]["pbp"].setChecked(True)
        for fill in ("solid", "heatmap_rcs"):
            with self.subTest(fill):
                self.window.pbp_fill_mode = fill
                self.plot(0)
                band, = self.window.plot_ax.collections
                self.scale(-60.0, 0.0)
                inner, outer = np.percentile(self.levels(band), (0, 100))
                self.assertLess(-32.0, inner)
                self.assertLess(inner + 10.0, outer)
                for low, expected in ((-40.0, inner), (-20.0, -20.0)):
                    self.scale(low, 0.0)
                    levels = self.levels(band)
                    self.assertAlmostEqual(levels.min(), expected, delta=2 * self.pixel())
                    self.assertAlmostEqual(levels.max(), outer, delta=2 * self.pixel())

    def test_a_dot_stays_at_its_level(self):
        """A sample between two gaps is a dot. Below the scale it is hidden, and doesn't stand at the center."""
        self.add(dataset(np.where(AZIMUTH == 135.0, -10.0, np.nan)), "dot")
        self.plot(0)
        for low in (-30.0, -20.0, -50.0):
            self.scale(low, 0.0)
            line, = (line for line in self.window.plot_ax.lines if np.isfinite(line.get_ydata()).any())
            levels = self.levels(line)
            self.assertAlmostEqual((levels.min() + levels.max()) / 2, -10.0, delta=self.pixel())
        self.scale(-5.0, 0.0)
        self.assertEqual(ink(line)[0].size, 0)

    def test_a_marker_stays_at_its_level(self):
        """Neither is it at the center for a sample below the scale, nor does a click there find such a sample."""
        window = self.window
        self.add(dataset(np.where(AZIMUTH == 135.0, -10.0, -25.0)), "peak")
        self.plot(0)
        line, = window.plot_ax.lines
        for index in np.flatnonzero((AZIMUTH == 135.0) | (AZIMUTH == 110.0)):
            window._add_plot_marker(line, int(index))
        low, high = window._plot_marker_list()
        for smallest in (-60.0, -30.0, -20.0):
            self.scale(smallest, 0.0)
            for marker, level in ((low, -25.0), (high, -10.0)):
                levels = ink(marker["artist"])[1]
                self.assertEqual(levels.size > 0, level > smallest)
                if levels.size:
                    self.assertAlmostEqual((levels.min() + levels.max()) / 2, level, delta=1.5 * self.pixel())
        center = window.plot_ax.transAxes.transform((0.5, 0.5))
        self.assertFalse(window._nearest_line_point([line], *center)[0] < 20.0)

    def test_a_peak_between_two_levels_below_the_scale(self):
        self.add(dataset(np.array([-21.0, 0.0, -21.0]), azimuth=np.array([130.0, 135.0, 140.0])), "peak")
        self.plot(0)
        self.scale(-20.0, 10.0)
        line, = self.window.plot_ax.lines
        levels = self.levels(line)
        self.assertAlmostEqual(levels.min(), -20.0, delta=2 * self.pixel())
        self.assertAlmostEqual(levels.max(), 0.0, delta=2 * self.pixel())

    def test_a_gap_stays_a_gap(self):
        """No line crosses it, and none runs to the center beside it."""
        self.add(dataset(np.where(abs(AZIMUTH - 135.0) < 10.0, np.nan, -25.0)), "gap")
        self.plot(0)
        for low in (-60.0, -40.0):
            self.scale(low, 0.0)
            line, = self.window.plot_ax.lines
            self.assertEqual(self.levels(line, 130.0, 140.0).size, 0)
            levels = self.levels(line)
            self.assertAlmostEqual(levels.min(), -25.0, delta=2 * self.pixel())
            self.assertAlmostEqual(levels.max(), -25.0, delta=2 * self.pixel())
        self.scale(-20.0, 0.0)      # Now the whole curve is at the center, where a pixel has no azimuth of its own.
        self.assertFalse((ink(line)[1] > -20.0 + 2 * self.pixel()).any())


class PeakWithoutTheWindow(unittest.TestCase):
    AZIMUTH, LEVELS = np.array([130.0, 135.0, 140.0]), np.array([-21.0, 0.0, -21.0])

    def assertPeakDrawn(self, figure):
        axes, = figure.axes
        self.assertEqual(axes.get_ylim(), (-20.0, 10.0))
        line, = axes.lines
        _azimuth, level = ink(line)
        self.assertAlmostEqual(level.min(), -20.0, delta=1.0)
        self.assertAlmostEqual(level.max(), 0.0, delta=1.0)

    def test_on_a_slide(self):
        slide = report.PlotSpec("p", "azimuth_polar", "Peak", "Azimuth", "RCS", (
            report.PlotSeries(tuple(self.AZIMUTH), tuple(self.LEVELS), label="peak"),), y_limits=(-20.0, 10.0))
        with patch.object(Figure, "savefig", autospec=True) as saved:
            saved.side_effect = lambda figure, *args, **kwargs: self.assertPeakDrawn(figure)
            report.render_plot_png(slide, Path("not written.png"), width_points=400, height_points=300)
        saved.assert_called_once()

    def test_in_a_script(self):
        figure = plot_datasets([("peak", dataset(self.LEVELS, azimuth=self.AZIMUTH))], mode="azimuth_polar",
                               azimuths=self.AZIMUTH, elevations=[0.0], frequencies=[8.0], polarization="VV")
        figure.axes[0].set_ylim(-20.0, 10.0)
        self.assertPeakDrawn(figure)


if __name__ == "__main__":
    unittest.main()
