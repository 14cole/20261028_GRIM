"""Check the figures that recorded Python scripts draw."""
import unittest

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


if __name__ == "__main__":
    unittest.main()
