"""Check that titles stay in their place, that plots show every sample, that the preview has the slide's shape, and that exported files are complete or a reason is given."""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from matplotlib import image as plt_image, rc_context
from matplotlib.figure import Figure
from matplotlib.mathtext import MathTextParser
from PySide6.QtWidgets import QApplication

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import report, workspace
from GRIM_Backend.reports.plot_data import DUAL_COPOLARIZATION, build_frequency_spec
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


class DollarSigns(unittest.TestCase):
    def test_a_name_is_no_formula(self):
        for name in ("cost $A__B$", "run $5 to $6"):       # The first is no valid formula.
            plot = report.PlotSpec("p", "frequency", name, "x", "y",
                                   (report.PlotSeries((1.0, 2.0), (1.0, 2.0), label=name),), show_legend=True)
            with (self.subTest(name), tempfile.TemporaryDirectory() as folder, rc_context({"text.parse_math": True}),
                  patch.object(MathTextParser, "parse", autospec=True) as formula):
                report.render_plot_png(plot, Path(folder) / "plot.png", width_points=400, height_points=300)
                formula.assert_not_called()
                report.render_master_legend_png([report.LegendEntry(name, 0)], Path(folder) / "legend.png",
                                                width_points=400, height_points=30)
                formula.assert_not_called()


class LoneSampleTests(unittest.TestCase):
    """A sample between two gaps has no line to a neighbor."""

    def ink(self, kind, levels, folder):
        """Draw levels at 0, 30, 60, ... degrees and tell at which of them the picture has the curve's color."""
        angles = tuple(30.0 * index for index in range(len(levels)))
        plot = report.PlotSpec(
            "p", kind, "P", "x", "y", (report.PlotSeries(angles, levels, label="D", color="#0000ff"),),
            x_limits=(-180.0, 180.0) if kind == "azimuth_polar" else (-10.0, 190.0), y_limits=(-10.0, 30.0),
            show_legend=False)
        save, places = Figure.savefig, []

        def measure(figure, *args, **options):
            save(figure, *args, **options)
            axes = figure.axes[0]
            turned = np.deg2rad(angles) if kind == "azimuth_polar" else angles
            places.extend(axes.transData.transform([(x, y) for x, y in zip(turned, levels)]))

        path = Path(folder) / "plot.png"
        with patch.object(Figure, "savefig", measure):
            report.render_plot_png(plot, path, width_points=320, height_points=230)
        picture = plt_image.imread(path)
        blue = (picture[..., 2] > 0.8) & (picture[..., 0] < 0.4)
        return [bool(np.isfinite(y) and blue[(row := round(len(picture) - y)) - 2:row + 3, round(x) - 2:round(x) + 3].any())
                for x, y in places]

    def test_it_is_drawn_beside_a_line(self):
        gap = float("nan")
        with tempfile.TemporaryDirectory() as folder:
            for kind in ("azimuth_rect", "azimuth_polar"):
                for levels in ((20.0, gap, 0.0, 0.0, gap, 10.0), (0.0, 0.0, gap, 20.0, gap, 0.0),
                               (20.0, gap, 10.0, gap, 0.0), (5.0,)):
                    with self.subTest(kind=kind, levels=levels):
                        self.assertEqual(self.ink(kind, levels, folder), [value == value for value in levels])

    def test_a_whole_line_has_no_markers(self):
        drawn = []
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(Figure, "savefig", lambda figure, *args, **options: drawn.extend(figure.axes[0].lines)):
            report.render_plot_png(a_plot(), Path(folder) / "plot.png", width_points=320, height_points=230)
        self.assertEqual([line.get_marker() for line in drawn], ["None"])


class Placeholder:
    """A title placeholder 850 points wide, with PowerPoint's text measurements."""

    MarginTop = MarginBottom = 3.6
    Text = ""

    def __init__(self, height, size, anchor=3, auto_size=-2):
        self.TextFrame = self.TextRange = self
        self.Font = SimpleNamespace(Size=size)
        self.height, self.VerticalAnchor, self.AutoSize = height, anchor, auto_size

    @property
    def BoundHeight(self):
        return 1.2 * self.Font.Size * np.ceil(0.55 * self.Font.Size * len(self.Text) / 850.0)

    @property
    def Height(self):
        return max(self.height, self.BoundHeight + 7.2) if self.AutoSize == 1 else self.height

    @property
    def text_top(self):
        spare = self.Height - self.BoundHeight
        return {1: self.MarginTop, 3: spare / 2, 4: spare - self.MarginBottom}[self.VerticalAnchor]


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

    def fill_placeholder(self, text, **settings):
        shape = Placeholder(**settings)
        filled = report.PowerPointComBridge._add_or_fill_title(
            SimpleNamespace(Shapes=SimpleNamespace(Title=shape)), self.box, text,
            use_layout_placeholder=True, size=21.0, color=0)
        self.assertIs(filled, shape)
        return shape

    def test_a_team_template_title_shrinks_only_when_it_overflows(self):
        for auto_size in (-2, 0, 1):        # shrink on overflow, nothing, and grow with the text
            for length, resized in ((40, False), (105, True), (155, True), (255, True)):
                with self.subTest(auto_size=auto_size, length=length):
                    shape = self.fill_placeholder("x" * length, height=57.2, size=28.0, auto_size=auto_size)
                    self.assertEqual(shape.Font.Size < 28.0, resized)
                    self.assertGreaterEqual(shape.Font.Size, 8.0)
                    self.assertEqual(shape.Height, 57.2)
                    self.assertLessEqual(shape.BoundHeight, 57.7)
                    self.assertEqual(shape.AutoSize, -2 if auto_size == -2 else 0)

    def test_one_line_that_fits_its_low_placeholder_keeps_its_size(self):
        # 21 point text is 25.2 points high; the margins leave only 20.4 of 27.6.
        for anchor, size in ((3, 21.0), (1, 20.0), (4, 20.0)):      # middle, top, bottom
            with self.subTest(anchor=anchor):
                shape = self.fill_placeholder("RCS", height=27.6, size=21.0, anchor=anchor)
                self.assertEqual(shape.Font.Size, size)
                self.assertGreaterEqual(shape.text_top, -0.5)
                self.assertLessEqual(shape.text_top + shape.BoundHeight, 27.6 + 0.5)

    def test_a_title_that_cannot_be_measured_is_kept_once(self):
        shape = SimpleNamespace(TextFrame=SimpleNamespace(TextRange=SimpleNamespace()))
        filled = report.PowerPointComBridge._add_or_fill_title(
            SimpleNamespace(Shapes=SimpleNamespace(Title=shape)), self.box, "RCS",
            use_layout_placeholder=True, size=21.0, color=0)
        self.assertIs(filled, shape)        # and no second title in a text box
        self.assertEqual(shape.TextFrame.TextRange.Text, "RCS")

    def test_a_long_word_does_not_hang(self):
        size, _lines = report.fit_slide_title("x" * 500, self.box, 21.0)
        self.assertGreater(size, 0)

    def test_a_title_that_cannot_fit_is_named(self):
        for title, named in (("RCS Azimuth Sweeps", ()), ((WORDS * 5)[:400].strip(), ()),
                             ("x" * 100, ()), ("x" * 500, ("x" * 40 + "…",))):
            with self.subTest(length=len(title)):
                warnings = report.slide_title_warnings(report.plan_frequency_slides([a_plot()], slide_titles=title))
                self.assertEqual(len(warnings), len(named), warnings)
                for shown, warning in zip(named, warnings):
                    self.assertIn(f"“{shown}” is too long for its box", warning)
                size, lines = report.fit_slide_title(title, self.box, 21.0)
                fits = (max(report._text_width(line, size, "Arial") for line in lines.split("\n")) <= self.box.width
                        and ("\n" not in lines or 1.2 * size * (lines.count("\n") + 1) <= self.box.height))
                self.assertEqual(fits, not warnings)

    def test_a_template_title_that_leaves_its_box_is_found(self):
        """A box that doesn't wrap has one long line, and the height of that fits."""
        for left, top, width, height, leaves in (
                (0.0, 0.0, 449.0, 34.0, False), (0.0, 0.0, 850.5, 57.0, False), (0.0, 0.0, 900.0, 34.0, True),
                (0.0, 0.0, 800.0, 90.0, True),
                # It starts inside the box, or before it.
                (10.0, 11.0, 840.5, 46.7, False), (10.0, 0.0, 846.0, 34.0, True), (0.0, 30.0, 449.0, 34.0, True),
                (-6.0, 0.0, 449.0, 34.0, True), (0.0, -6.0, 449.0, 34.0, True), (-0.5, -0.5, 449.0, 34.0, False)):
            with self.subTest(left=left, top=top, width=width, height=height):
                text = SimpleNamespace(BoundLeft=55.0 + left, BoundTop=30.0 + top, BoundWidth=width, BoundHeight=height)
                shape = SimpleNamespace(TextFrame=SimpleNamespace(TextRange=text), Left=55.0, Top=30.0, Width=850.0, Height=57.2)
                self.assertEqual(report.PowerPointComBridge._leaves_its_shape(shape), leaves)
        self.assertFalse(report.PowerPointComBridge._leaves_its_shape(SimpleNamespace()))      # can't be measured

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

    def test_a_page_that_could_not_be_drawn_can_be_turned_to_again(self):
        """The first page of a polarization has six plots, the second one."""
        self.tab.select_frequencies(np.linspace(8.0, 12.0, 7))
        both = self.tab.polarization_combo
        both.setCurrentIndex(both.findData(DUAL_COPOLARIZATION))
        self.assertTrue(self.tab.build_preview(), self.tab.last_error)
        figure = self.tab.preview_canvas.figure

        def state():
            return (self.tab.page_label.text(), self.tab.previous_slide_button.isEnabled(),
                    self.tab.next_slide_button.isEnabled(), len(figure.axes))

        first = state()
        full = OSError(28, "No space left on device")
        with patch.object(workspace, "render_plot_png", side_effect=full) as render:
            self.tab.next_slide_button.click()
            render.assert_called_once()
        self.assertIn("No space left on device", self.tab.last_error)
        self.assertEqual(state(), first, "the first page is still shown, with all its plots")
        self.tab.next_slide_button.click()
        second = state()
        self.assertEqual((first[0], second), ("Slide 1 of 4", ("Slide 2 of 4", True, True, first[-1] - 5)))
        self.tab.next_slide_button.click()
        self.assertEqual(state(), ("Slide 3 of 4", True, True, first[-1]))
        self.tab.previous_slide_button.click()
        self.assertEqual(state(), second)
        with patch.object(self.tab.preview_canvas, "render_slide", side_effect=full):     # Not even the second page.
            self.tab.previous_slide_button.click()
        self.assertEqual(state(), second)
        self.tab.previous_slide_button.click()
        self.assertEqual(state(), first)

    def test_a_name_with_dollar_signs_is_no_formula(self):
        self.tab.set_dataset_catalog([DatasetCatalogEntry("d", "cost $A__B$", sweep())])
        self.tab.deck_title_edit.setText("cost $A__B$")
        with rc_context({"text.parse_math": True}), patch.object(MathTextParser, "parse", autospec=True) as formula:
            self.assertTrue(self.tab.build_preview(), self.tab.last_error)
            self.tab.preview_canvas.draw()
            formula.assert_not_called()

    def test_messages_keep_their_size_on_screen(self):
        canvas, heights = self.tab.preview_canvas, []
        for size in ((1400, 800), (560, 320)):
            canvas.resize(*size)
            self.app.processEvents()
            canvas.show_feedback("Slide preview", "Choose datasets.")
            canvas.draw()
            heights.append(canvas.figure.axes[0].texts[1].get_window_extent().height)
        self.assertAlmostEqual(*heights, delta=2)


    def test_a_long_message_stays_on_the_page(self):
        canvas = self.tab.preview_canvas
        message = "PowerPoint export unavailable. " + WORDS * 4
        for size in ((1700, 420), (520, 700), (1200, 675)):
            canvas.show_feedback("Slide preview needs attention", message)
            canvas.resize(*size)
            self.app.processEvents()
            canvas.draw()
            page = canvas.figure.axes[0].get_window_extent()
            with self.subTest(size=size):
                for text in canvas.figure.axes[0].texts:
                    shown = text.get_window_extent()
                    self.assertGreaterEqual(shown.x0, page.x0)
                    self.assertLessEqual(shown.x1, page.x1)
                self.assertEqual(text.get_text().split(), message.split())


class HeldReportTests(unittest.TestCase):
    """The old report is open in PowerPoint, so Windows does not let GRIM replace it."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.output = Path(folder.name).resolve() / "report.pptx"
        self.output.write_bytes(b"old report")
        self.written = []
        waiting = patch.object(report.time, "sleep")
        waiting.start()
        self.addCleanup(waiting.stop)
        self.plan = report.plan_frequency_slides([a_plot()])

    def write(self, plan, images, output, **options):
        self.written.append(output)
        output.write_bytes(b"new report")

    def export(self, *, overwrite=True):
        return report.export_powerpoint_report(self.plan, self.output, overwrite=overwrite,
                                               writer=SimpleNamespace(write=self.write))

    def refused(self, message=r"report\.pptx can't be replaced.*open in PowerPoint.*read-only", **options):
        with self.assertRaises(RuntimeError) as caught:
            self.export(**options)
        self.assertRegex(str(caught.exception), message)
        self.assertEqual(self.output.read_bytes(), b"old report")
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_it_is_found_out_before_rendering(self):
        with patch.object(report, "open", create=True, side_effect=PermissionError(13, "Permission denied")):
            self.refused()
        self.assertEqual(self.written, [])

    def test_it_is_explained_if_opened_meanwhile(self):
        with patch.object(report.os, "replace", side_effect=PermissionError(13, "Access is denied")):
            self.refused()
        self.assertEqual(len(self.written), 1)

    def test_a_new_file_held_by_a_scanner_is_not_blamed_on_the_old_report(self):
        remove, held = Path.unlink, [True]

        def unlink(path, *args, **options):
            if held:                    # the scanner lets go after the first try
                held.pop()
                raise PermissionError(13, "Access is denied")
            remove(path, *args, **options)

        with patch.object(report.os, "replace", side_effect=PermissionError(13, "Access is denied")), \
                patch.object(Path, "unlink", unlink):
            self.refused(r"report\.pptx could not be saved.*holding the new file.*old report is unchanged")

    def test_a_folder_that_forbids_renaming_is_named(self):
        def unlink(path, *args, **options):
            raise refusal

        for code, message in ((5, "can't be renamed or deleted. Choose another folder."),
                              (32, "is holding the new file. Export it again.")):
            refusal = PermissionError(13, "Refused")
            refusal.winerror = code
            with self.subTest(code=code), self.assertRaises(RuntimeError) as caught, \
                    patch.object(report.os, "replace", side_effect=refusal), patch.object(Path, "unlink", unlink):
                self.export()
            left, = (path for path in self.output.parent.iterdir() if path != self.output)
            self.assertIn(f"could not delete its temporary file {left.name} in {self.output.parent}. Delete it yourself.",
                          str(caught.exception))
            left.unlink()
            self.assertIn(message, str(caught.exception))
            self.assertEqual(str(self.output.parent) in str(caught.exception).split("GRIM could not delete")[0], code == 5)
            self.assertIn("The old report is unchanged.", str(caught.exception))

    def test_a_file_left_by_a_failed_job_is_named(self):
        """Whatever the reason was, it comes first. Without a file left behind it stays as it is."""
        def fail(plan, images, output, **options):
            if writes:
                output.write_bytes(b"half a report")
            raise ValueError("PowerPoint went away")

        for writes, refuses in ((False, True), (True, False), (True, True)):
            held = patch.object(Path, "unlink", side_effect=PermissionError(13, "In use")) if refuses else nullcontext()
            with self.subTest(writes=writes, refuses=refuses), patch.object(self, "write", fail), held, \
                    self.assertRaises((ValueError, RuntimeError)) as caught:
                self.export()
            left = [path for path in self.output.parent.iterdir() if path != self.output]
            self.assertEqual(len(left), writes and refuses)
            if left:
                self.assertRegex(str(caught.exception), "^PowerPoint went away. GRIM could not delete its "
                                 f"temporary file {re.escape(left[0].name)} in ")
                left[0].unlink()
            else:
                self.assertEqual(str(caught.exception), "PowerPoint went away")

    def test_a_file_that_is_released_in_a_moment_is_waited_for(self):
        replace, refusals = os.replace, [1, 2, 3]

        def busy(*paths):
            if refusals:
                refusals.pop()
                raise PermissionError(13, "Access is denied")
            replace(*paths)

        with patch.object(report.os, "replace", busy):
            self.export()
        self.assertEqual(self.output.read_bytes(), b"new report")

    def test_a_file_that_comes_during_the_export_is_kept(self):
        """Nobody was asked about it, because it wasn't there when Export was clicked."""
        write = self.write

        def write_and_save(plan, images, output, **options):
            write(plan, images, output)
            self.output.write_bytes(b"old report")

        def refuse(source, target):         # Windows, for a file that comes at the last moment
            self.output.write_bytes(b"old report")
            raise FileExistsError(17, "File exists")

        message = r"report\.pptx was saved by another program during the export.*Export again to replace it"
        with self.subTest("before the job begins"):
            self.refused(message, overwrite=False)
            self.assertEqual(self.written, [])
        for moment, change in (("while the report is written", patch.object(self, "write", write_and_save)),
                               ("at the last moment", patch.object(report.os, "rename", refuse))):
            with self.subTest(moment), change:
                self.output.unlink()
                self.refused(message, overwrite=False)
        self.output.unlink()
        self.export(overwrite=False)
        self.assertEqual(self.output.read_bytes(), b"new report")

    def test_a_file_that_changes_after_it_was_agreed_to_is_kept(self):
        """The user agreed to replace the report that was there when the export began."""
        write, replace = self.write, os.replace

        def write_and_save(plan, images, output, **options):
            write(plan, images, output)
            self.output.write_bytes(b"old report")
            os.utime(self.output, ns=(later, later))

        def held_while_saving(*paths):      # Windows, while the other program writes
            write_and_save(None, None, self.written[-1])
            raise PermissionError(13, "Access is denied")

        for moment, change in (("while the report is written", patch.object(self, "write", write_and_save)),
                               ("while GRIM waits for it", patch.object(report.os, "replace", held_while_saving))):
            for content, seconds in ((b"earlier", 0), (b"old report", 1)):      # another size or another time
                with self.subTest(moment, content=content), change:
                    self.output.write_bytes(content)
                    later = self.output.stat().st_mtime_ns + seconds * 10 ** 9
                    self.refused(r"report\.pptx was saved by another program during the export.*Export again to replace it")
        self.assertIs(os.replace, replace)
        self.output.write_bytes(b"old report")
        with patch.object(self, "write", lambda *args, **options: (write(*args, **options), self.output.unlink())):
            self.export()                   # It is gone, so there is nothing to keep.
        self.assertEqual(self.output.read_bytes(), b"new report")

    def test_a_free_report_is_replaced(self):
        self.export()
        self.assertEqual(self.output.read_bytes(), b"new report")

    def test_nothing_is_replaced_unasked(self):
        with self.assertRaisesRegex(RuntimeError, "GRIM left it unchanged"):
            report.export_powerpoint_report(self.plan, self.output, writer=SimpleNamespace(write=self.write))
        self.assertEqual(self.output.read_bytes(), b"old report")

    def test_pictures_that_cannot_be_deleted_are_named(self):
        """Another program holds one for a moment, or for good."""
        remove, scratch = shutil.rmtree, self.output.parent / "scratch"

        def held(path, *args, **options):
            if refusals and Path(path).parent == scratch:
                refusals.pop()
            else:
                remove(path, *args, **options)

        for refusals in ([], [1] * 3, [1] * 100):
            notes, told = [], len(refusals) > 3
            # The tempfile of some Pythons keeps shutil.rmtree under a name of its own.
            with (self.subTest(refusals=len(refusals)), patch.object(shutil, "rmtree", held),
                  patch.object(tempfile, "_rmtree", held, create=True)):
                report.export_powerpoint_report(
                    self.plan, self.output, overwrite=True, temporary_parent=scratch, notes=notes,
                    writer=SimpleNamespace(write=lambda *args, **options: self.write(*args, **options) or ("A remark.",)))
                self.assertEqual(self.output.read_bytes(), b"new report")
                left = list(scratch.iterdir())
                self.assertEqual((len(left), len(list(scratch.rglob("*.png"))) > 0), (told, told))
                self.assertEqual(notes, [f"Warning: GRIM could not delete its temporary folder {folder}, which holds "
                                         "pictures of the plots. Delete it yourself." for folder in left] + ["A remark."])


class ImageExportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.output = Path(folder.name).resolve() / "images"
        plots = [report.PlotSpec(name, "frequency", "P | VV", "Frequency (GHz)", "RCS (dBsm)",
                                 (report.PlotSeries((1.0, 2.0), (1.0, 2.0), label="D"),)) for name in ("a", "b")]
        self.plan = report.plan_frequency_slides(plots, slide_titles="Two: plots", master_legend=True)

    def check_images(self):
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])
        manifest = json.loads((self.output / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual((manifest["schema"], manifest["slide_count"], manifest["plot_count"]),
                         ("grim.report_images.v1", 2, 2))
        listed = [self.output / "manifest.json"]
        for slide in manifest["slides"]:
            plot, = slide["plots"]
            self.assertEqual((plot["title"], plot["units"]), ("P | VV", {"x": "GHz", "y": "dBsm"}))
            listed += [self.output / picture["relative_path"] for picture in (plot, slide["legend"])]
        self.assertEqual(set(listed), {path for path in self.output.rglob("*") if path.is_file()})
        for path in listed[1:]:
            self.assertEqual(path.read_bytes()[:4], b"\x89PNG")

    def test_the_manifest_lists_every_picture(self):
        report.export_report_images(self.plan, self.output)
        self.check_images()

    def test_a_last_look_that_fails_does_not_make_it_an_error(self):
        """The folder has its name by then, so nothing is left to delete."""
        remove, refused = shutil.rmtree, []

        def fails(path, *args, **options):
            if self.output.exists():
                refused.append(path)
                raise OSError(5, "Input/output error")
            remove(path, *args, **options)

        # The tempfile of some Pythons keeps shutil.rmtree under a name of its own.
        with patch.object(shutil, "rmtree", fails), patch.object(tempfile, "_rmtree", fails, create=True):
            self.assertEqual(report.export_report_images(self.plan, self.output), self.output)
        self.assertEqual(len(refused), 1)
        self.check_images()

    def test_a_failed_export_leaves_nothing(self):
        for when, fault in (("while the plots are drawn", {"renderer": Mock(side_effect=ValueError("No plot"))}),
                            ("at the end", {})):
            with (self.subTest(when), patch.object(report.os, "rename", side_effect=ValueError("No plot")),
                  self.assertRaisesRegex(ValueError, "No plot")):
                report.export_report_images(self.plan, self.output, **fault)
            self.assertEqual(list(self.output.parent.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
