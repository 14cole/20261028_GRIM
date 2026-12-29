"""Check the colors, line styles and legend of the result plot in the solver tab.

    python -m unittest tests.test_gui_result_plot      # from the GHOST folder
"""
import math
import os
from pathlib import Path
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path[:0] = [str(Path(__file__).resolve().parents[n]) for n in (1, 3)]       # ghost_backend and GRIM_Backend

try:
    from PySide6.QtWidgets import QApplication
    from ghost_backend.ui import solver
    from ghost_backend.ui.app import GhostWorkspace
except ImportError as error:
    raise unittest.SkipTest(f"The desktop interface is not installed: {error}")
from matplotlib.colors import to_hex, to_rgb
import numpy as np

DARK = dict(background="#0b1222", text="#ffffff", grid="#334155")
LIGHT = dict(background="#d4d0c8", text="#000000", grid="#808080")
BACKGROUNDS = "#0b1222", "#19162f", "#1f2937", "#d4d0c8"        # of the themes of GRIM


def contrast(*colors):
    """Of two colors, as the W3C defines it: 1 to 21, and at least 3 for lines."""
    channels = np.array([to_rgb(color) for color in colors])
    linear = np.where(channels <= 0.04045, channels / 12.92, ((channels + 0.055) / 1.055) ** 2.4)
    darker, brighter = sorted(linear @ (0.2126, 0.7152, 0.0722))
    return (brighter + 0.05) / (darker + 0.05)


def result(frequencies, incidences=None, step=30, solver_name="2d"):
    """A made-up result, monostatic without incidences."""
    def rows(shift):
        return [dict(frequency_ghz=float(frequency), theta_scat_deg=float(angle),
                     theta_inc_deg=float(angle if incidence is None else incidence),
                     rcs_linear=1.5 + math.cos(math.radians(angle) + frequency + shift + (incidence or 0) / 50))
                for frequency in frequencies for incidence in (incidences or [None])
                for angle in range(0, 361, step)]
    channels = dict(VV=rows(0), HH=rows(1))
    return dict(samples=channels["VV"], co_solved_samples=channels, solver=solver_name, metadata={},
                scattering_mode="bistatic" if incidences else "monostatic")


class ResultPlotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        window = GhostWorkspace()
        self.addCleanup(window.deleteLater)
        self.tab = window.solver_tab
        self.tab.apply_plot_theme(**DARK)

    def show_result(self, made_up):
        self.tab.last_result = made_up
        self.tab._select_result_view("rcs")
        self.tab.canvas.draw()
        self.ax = self.tab.canvas.ax
        return {(line.get_label(), to_hex(line.get_color()), line.get_linestyle()) for line in self.ax.lines}

    def legend(self):
        return [text.get_text() for text in self.ax.get_legend().get_texts()]

    def test_one_color_per_frequency_and_one_style_per_polarization(self):
        for theme in (DARK, LIGHT):
            for count in (2, 6, 10, 40):
                with self.subTest(background=theme["background"], frequencies=count):
                    self.tab.apply_plot_theme(**theme)
                    frequencies = range(1, count + 1)
                    lines = self.show_result(result(frequencies))
                    self.assertEqual(len(lines), 2 * count)
                    colors = {name.split(",")[0]: color for name, color, _ in lines}
                    self.assertEqual(len(set(colors.values())), count)
                    self.assertEqual({(name.split(", ")[1], color == colors[name.split(",")[0]], style)
                                      for name, color, style in lines}, {("VV", True, "-"), ("HH", True, "--")})

    def test_the_legend_names_every_frequency(self):
        for count in (2, 10, 12):
            with self.subTest(frequencies=count):
                self.show_result(result(range(1, count + 1)))
                self.assertEqual(self.legend(), [f"{f} GHz" for f in range(1, count + 1)] + ["VV", "HH"])
                self.assertEqual(len(self.tab.canvas.fig.axes), 1)

    def test_a_single_frequency(self):
        self.show_result(result([3]))
        self.assertEqual(self.legend(), ["3 GHz, VV", "3 GHz, HH"])

    def test_a_color_bar_for_many_frequencies(self):
        self.show_result(result(range(1, 14)))
        self.assertEqual(self.legend(), ["VV", "HH"])
        self.assertEqual(self.tab.canvas.fig.axes[1].get_ylabel(), "Frequency (GHz)")
        self.show_result(result([1, 2]))
        self.assertEqual(len(self.tab.canvas.fig.axes), 1)

    def test_bistatic(self):
        self.show_result(result([1, 2], [30]))
        self.assertEqual(self.legend(), ["1 GHz", "2 GHz", "VV", "HH"])
        self.assertTrue(self.ax.get_title().endswith(", incident 30\u00b0"))
        self.show_result(result([1], [0, 30]))
        self.assertEqual(self.legend(), ["Incident 0\u00b0", "Incident 30\u00b0", "VV", "HH"])
        self.show_result(result([1, 2], [0, 30]))
        self.assertEqual(self.legend()[1:3], ["1 GHz, incident 30\u00b0", "2 GHz, incident 0\u00b0"])
        self.assertEqual(len({line.get_color() for line in self.ax.lines}), 4)
        self.show_result(result([1], range(0, 361, 10)))
        self.assertEqual(self.tab.canvas.fig.axes[1].get_ylabel(), "Incident azimuth (\u00b0)")
        self.show_result(result([1, 2], range(0, 361, 10)))
        self.assertEqual(self.legend(), ["1 GHz, 37 incident azimuths", "2 GHz, 37 incident azimuths", "VV", "HH"])

    def test_every_curve_stands_out_in_every_theme(self):
        for background in BACKGROUNDS:
            self.tab.apply_plot_theme(**dict(LIGHT if background == LIGHT["background"] else DARK, background=background))
            for count in (6, 7, 40):
                with self.subTest(background=background, frequencies=count):
                    weakest = min(self.show_result(result(range(1, count + 1))), key=lambda line: contrast(line[1], background))
                    self.assertGreaterEqual(contrast(weakest[1], background), 3, weakest[0])

    def test_the_legend_beside_a_color_bar_leaves_the_title_free(self):
        for size in ((4.8, 4.5), (4.8, 5.7), (7.4, 4.2), (20, 12)):       # in windows 1024, 1280 and 2560 wide
            self.tab.canvas.fig.set_size_inches(*size)
            for made_up in (result(range(1, 15)), result(range(1, 15), [-157.5]), result([1], range(0, 361, 10))):
                self.show_result(made_up)
                title, legend = self.ax.title.get_window_extent(), self.ax.get_legend().get_window_extent()
                with self.subTest(self.ax.get_title(), size=size):
                    self.assertFalse(title.overlaps(legend))
                    self.assertFalse(legend.overlaps(self.ax.get_window_extent()))
                    self.assertGreaterEqual(min(title.x0, legend.x0), 0)
                    self.assertLessEqual(max(title.x1, legend.x1), self.tab.canvas.fig.bbox.x1)

    def test_the_live_plot_has_the_colors_of_the_finished_one(self):
        whole = result([1, 2, 3])
        self.tab._start_rcs_preview("2d_monostatic", [1., 2., 3.])
        for frequency in (3, 1):
            self.tab._append_rcs_lines(self.tab._preview_curves.setdefault(
                float(frequency), solver.frequency_curves(result([frequency]), "2d_monostatic")), [1., 2., 3.])
        self.tab._update_rcs_legend()
        self.ax = self.tab.canvas.ax
        self.assertEqual(self.legend(), ["1 GHz", "3 GHz", "VV", "HH"])
        live = {line.get_label(): line.get_color() for line in self.ax.lines}
        self.tab._discard_rcs_preview()
        self.show_result(whole)
        self.assertLessEqual(live.items(), {line.get_label(): line.get_color() for line in self.ax.lines}.items())

    def test_colors_for_the_other_background(self):
        self.show_result(result([1, 2]))
        dark = [line.get_color() for line in self.ax.lines]
        self.tab.apply_plot_theme(**LIGHT)
        self.assertEqual(len(self.tab.canvas.ax.lines), 4)
        self.assertFalse(set(dark) & {line.get_color() for line in self.tab.canvas.ax.lines})


if __name__ == "__main__":
    unittest.main()
