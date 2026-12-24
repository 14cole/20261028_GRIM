"""Check that titles stay in their place, that the preview has the slide's shape, and that a held report is explained."""
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from matplotlib.figure import Figure
from PySide6.QtWidgets import QApplication

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import report
from GRIM_Backend.reports.plot_data import build_frequency_spec
from GRIM_Backend.reports.workspace import DatasetCatalogEntry, PptWorkspace

WORDS = "Monostatic RCS of the coated and uncoated body at every measured elevation and polarization "


def sweep():
    azimuths = np.arange(-180.0, 181.0)
    return RcsGrid(azimuths, [0.0], np.linspace(8.0, 12.0, 7), ["VV", "HH"],
                   rcs_power=0.01 * (1 + np.random.default_rng(1).random((361, 1, 7, 2))))


def a_plot():
    return report.PlotSpec("p", "frequency", "P", "x", "y", (report.PlotSeries((1.0, 2.0), (1.0, 2.0)),))


class PlotTitleTests(unittest.TestCase):
    def test_a_long_plot_title_stays_in_its_picture(self):
        plot = build_frequency_spec(
            [("D", sweep())], azimuth=None, elevation=0.0, polarization="HH",
            azimuth_band=(179.0, -170.0), azimuth_percentile=90.0, azimuth_interpolate=True)
        frame = report.frequency_single_geometry().plot_frames[0]
        save, measured = Figure.savefig, []

        def measure(figure, *args, **options):
            figure.canvas.draw()
            title = figure.axes[0].title
            measured.append((title.get_text(), title.get_window_extent(), figure.bbox.width))
            return save(figure, *args, **options)

        with tempfile.TemporaryDirectory() as folder, patch.object(Figure, "savefig", measure):
            report.render_plot_png(plot, Path(folder) / "plot.png",
                                   width_points=frame.width, height_points=frame.height)
        (text, title, width), = measured
        self.assertTrue(text.endswith("| HH"), text)
        self.assertGreaterEqual(title.x0, 0)
        self.assertLessEqual(title.x1, width)


class SlideTitleTests(unittest.TestCase):
    box = report.azimuth_3x2_geometry().title

    def test_a_short_title_keeps_its_size(self):
        size, lines = report.fit_slide_title("RCS Azimuth Sweeps", self.box, 21.0)
        self.assertEqual((size, lines), (21.0, "RCS Azimuth Sweeps"))

    def test_a_long_title_fits_its_box(self):
        for length in (85, 100, 150, 250, 400):
            with self.subTest(length=length):
                title = (WORDS * 5)[:length].strip()
                size, lines = report.fit_slide_title(title, self.box, 21.0)
                self.assertEqual(lines.split(), title.split())
                count = lines.count("\n") + 1
                self.assertLess(size, 21.0)
                self.assertTrue(count == 1 or 1.2 * size * count <= self.box.height, (size, count))
                self.assertLessEqual(max(report._text_width(line, size, "Arial") for line in lines.split("\n")),
                                     self.box.width)

    def test_a_long_word_does_not_hang(self):
        size, _lines = report.fit_slide_title("x" * 500, self.box, 21.0)
        self.assertGreater(size, 0)

    def test_the_export_uses_the_fitted_size(self):
        added = []

        class Shapes:
            def AddTextbox(self, *place):
                text = SimpleNamespace(Font=SimpleNamespace(Color=SimpleNamespace()),
                                       ParagraphFormat=SimpleNamespace())
                added.append(text)
                return SimpleNamespace(TextFrame=SimpleNamespace(TextRange=text))

            def AddPicture(self, *place):
                return SimpleNamespace(ZOrder=lambda order: None)

        class Slides(list):
            Count = 0

            def Add(self, index, layout):
                return SimpleNamespace(Shapes=Shapes())

        title = (WORDS * 2)[:150].strip()
        presentation = SimpleNamespace(
            PageSetup=SimpleNamespace(SlideWidth=report.SLIDE_WIDTH_POINTS, SlideHeight=report.SLIDE_HEIGHT_POINTS),
            Slides=Slides())
        images = dict.fromkeys(((0, 0), (0, report.MASTER_LEGEND_IMAGE_INDEX)), Path(__file__))
        report.PowerPointComBridge()._populate_presentation(
            presentation, report.plan_frequency_slides([a_plot()], slide_titles=title), images)
        self.assertEqual(added[0].Text, title)
        self.assertAlmostEqual(added[0].Font.Size, report.fit_slide_title(title, self.box, 21.0)[0])


class PreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tab = PptWorkspace()
        self.addCleanup(self.tab.deleteLater)
        self.addCleanup(self.tab.dispose)
        self.tab.set_dataset_catalog([DatasetCatalogEntry("d", "D", sweep())])
        # On its own and shown, the canvas takes the sizes the tests give it.
        self.tab.preview_canvas.setMinimumSize(1, 1)
        self.tab.preview_canvas.setParent(None)
        self.addCleanup(self.tab.preview_canvas.deleteLater)
        self.tab.preview_canvas.show()

    def check_page(self):
        canvas = self.tab.preview_canvas
        canvas.draw()
        self.assertEqual(canvas.get_width_height(), (canvas.width(), canvas.height()))
        page, *frames = [axes.get_window_extent() for axes in canvas.figure.axes]
        self.assertAlmostEqual(page.width / page.height, 16 / 9, places=3)
        self.assertGreater(page.x0, 0)
        self.assertGreater(page.y0, 0)
        self.assertLess(page.x1, canvas.figure.bbox.width)
        self.assertLess(page.y1, canvas.figure.bbox.height)
        plan = self.tab._preview_plan.slides[0]
        scale = page.width / report.SLIDE_WIDTH_POINTS
        for shown, placement in zip(frames, plan.plots):
            np.testing.assert_allclose(
                [shown.x0 - page.x0, page.y1 - shown.y1, shown.width, shown.height],
                np.multiply([placement.frame.left, placement.frame.top, placement.frame.width,
                             placement.frame.height], scale), atol=0.01)
        title = canvas.figure.texts[0].get_window_extent()
        self.assertLessEqual(title.x1, page.x1)
        self.assertGreaterEqual(title.y0, max(frame.y1 for frame in frames))

    def test_the_page_keeps_its_shape_and_proportions(self):
        for title in ("RCS", (WORDS * 2)[:150]):
            self.tab.deck_title_edit.setText(title)
            self.tab.preview_canvas.resize(900, 500)
            self.app.processEvents()
            self.assertTrue(self.tab.build_preview(), self.tab.last_error)
            self.check_page()
            for size in ((1400, 700), (560, 900), (520, 293)):      # resized after it was drawn
                with self.subTest(title=title[:10], size=size):
                    self.tab.preview_canvas.resize(*size)
                    self.app.processEvents()
                    self.check_page()

    def test_messages_keep_their_size_on_screen(self):
        canvas, heights = self.tab.preview_canvas, []
        for size in ((1400, 800), (560, 320)):
            canvas.resize(*size)
            self.app.processEvents()
            canvas.show_feedback("Slide preview", "Choose datasets.")
            canvas.draw()
            heights.append(canvas.figure.axes[0].texts[1].get_window_extent().height)
        self.assertAlmostEqual(*heights, delta=2)


class HeldReportTests(unittest.TestCase):
    """The old report is open in PowerPoint, so Windows does not let GRIM replace it."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.output = Path(folder.name).resolve() / "report.pptx"
        self.output.write_bytes(b"old report")
        self.written = []
        self.plan = report.plan_frequency_slides([a_plot()])

    def write(self, plan, images, output, **options):
        self.written.append(output)
        output.write_bytes(b"new report")

    def export(self):
        with self.assertRaises(RuntimeError) as caught:
            report.export_powerpoint_report(self.plan, self.output, writer=SimpleNamespace(write=self.write))
        self.assertRegex(str(caught.exception), r"report\.pptx can't be replaced.*open in PowerPoint.*read-only")
        self.assertEqual(self.output.read_bytes(), b"old report")
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_it_is_found_out_before_rendering(self):
        with patch.object(report, "open", create=True, side_effect=PermissionError(13, "Permission denied")):
            self.export()
        self.assertEqual(self.written, [])

    def test_it_is_explained_if_opened_meanwhile(self):
        with patch.object(report.os, "replace", side_effect=PermissionError(13, "Access is denied")):
            self.export()
        self.assertEqual(len(self.written), 1)

    def test_a_free_report_is_replaced(self):
        report.export_powerpoint_report(self.plan, self.output, writer=SimpleNamespace(write=self.write))
        self.assertEqual(self.output.read_bytes(), b"new report")


if __name__ == "__main__":
    unittest.main()
