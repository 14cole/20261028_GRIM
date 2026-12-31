"""Check the figures that recorded Python scripts draw."""
import io
import unittest
from unittest.mock import patch

from matplotlib import rc_context
from matplotlib.mathtext import MathTextParser
from matplotlib.text import Text
import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.scripting.plotting import plot_datasets


class PolarPlot(unittest.TestCase):
    def test_the_level_label_is_clear_of_the_angles(self):
        azimuth = np.arange(-180.0, 181.0, 5.0)
        field = (1.2 + np.cos(np.radians(3.0 * azimuth))).astype(complex)
        dataset = RcsGrid(azimuth, [0.0], [9.0], ["VV"], rcs=field[:, None, None, None],
                          units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})
        for zero in ("N", "NE", "E", "SE", "S", "SW", "W", "NW"):
            for options in ({}, {"scale": "linear"}):
                with self.subTest(zero=zero, **options):
                    figure = plot_datasets(
                        [("A", dataset)], mode="azimuth_polar", azimuths=azimuth, elevations=[0.0],
                        frequencies=[9.0], polarization="VV", polar_zero=zero, **options)
                    figure.canvas.draw()
                    axes, = figure.axes
                    self.assertTrue(axes.get_ylabel())
                    label = axes.yaxis.label.get_window_extent()
                    self.assertGreaterEqual(label.x0, 0)
                    angles = [text for text in axes.get_xticklabels() if text.get_text()]
                    self.assertEqual(len(angles), 8)
                    self.assertEqual([text.get_text() for text in angles if label.overlaps(text.get_window_extent())], [])


class DollarSigns(unittest.TestCase):
    def test_a_name_is_no_formula(self):
        """The other texts of a script can hold formulas."""
        names = "cost $A__B$", "run $5 to $6"       # The first is no valid formula.
        axes = np.arange(3.0), np.array([9.0, 10.0])
        datasets = [(name, RcsGrid(axes[0], [0.0], axes[1], ["VV"], rcs=np.ones((3, 1, 2, 1), complex),
                                   units={"azimuth": "deg", "elevation": "deg", "frequency": "GHz"})) for name in names]
        with rc_context({"text.parse_math": True}):
            for mode in ("azimuth_rect", "delta_map"):
                with self.subTest(mode), patch.object(MathTextParser, "parse", autospec=True) as formula:
                    figure = plot_datasets(datasets, mode=mode, azimuths=axes[0], elevations=[0.0],
                                           frequencies=axes[1], polarization="VV")
                    figure.savefig(io.BytesIO())
                    formula.assert_not_called()
                    self.assertTrue(any("$" in text.get_text() for text in figure.findobj(Text)))
                    self.assertTrue(figure.text(0.0, 0.0, r"$\lambda$").get_parse_math())


if __name__ == "__main__":
    unittest.main()
