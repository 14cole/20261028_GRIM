"""Check that GRIM leaves a template alone that is open in PowerPoint.

Asked to open a file that is open already, PowerPoint returns the presentation
the user has open, whatever the other arguments say. The stand-in below does
the same, so it shows whether GRIM edits, saves or closes the user's work.
"""
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
from PySide6.QtWidgets import QApplication, QMessageBox

from GRIM_Backend.datasets import result_storage
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports import report
from GRIM_Backend.reports.workspace import (
    DEFAULT_POWERPOINT_TEMPLATE, DatasetCatalogEntry, PptWorkspace)


class Items(list):
    """A PowerPoint collection, which counts from 1."""

    @property
    def Count(self):
        return len(self)

    def Item(self, index):
        return self[index - 1]


class Slide:
    def __init__(self, slides, name):
        self.slides, self.name, self.Shapes = slides, name, self
        self.Title = self.shape()

    @staticmethod
    def shape(*_place):
        text = SimpleNamespace(Font=SimpleNamespace(Color=SimpleNamespace()), ParagraphFormat=SimpleNamespace())
        return SimpleNamespace(TextFrame=SimpleNamespace(TextRange=text), ZOrder=lambda order: None)

    AddTextbox = AddPicture = shape

    def Delete(self):
        self.slides.remove(self)


class Slides(Items):
    def Add(self, index, layout):
        self.insert(index - 1, Slide(self, "report"))
        return self[index - 1]

    AddSlide = Add


class Presentation:
    def __init__(self, office, path):
        self.office, self.path, self.Saved = office, path, 0
        self.PageSetup = SimpleNamespace(SlideWidth=office.width, SlideHeight=540.0)
        self.Slides = Slides()
        self.Slides.extend(Slide(self.Slides, name) for name in ("example 1", "example 2"))
        layouts = Items(SimpleNamespace(Name=name, Shapes=SimpleNamespace(**office.title)) for name in office.layouts)
        master = SimpleNamespace(Name="GRIM Report Master", CustomLayouts=layouts)
        self.Designs = Items([SimpleNamespace(Name="Design", SlideMaster=master)])

    def SaveAs(self, path, _kind):
        if self.office.fault:
            raise OSError(self.office.fault)
        Path(path).write_text(" ".join(slide.name for slide in self.Slides), encoding="utf-8")

    def Close(self):
        self.office.file_was_there.append(self.path.is_file())
        self.office.Presentations.remove(self)


class Presentations(Items):
    def __init__(self, office):
        super().__init__()
        self.office = office

    def Open(self, path, **_options):
        path = Path(path)
        self.office.opened.append(path)
        for presentation in self:
            if os.path.samefile(presentation.path, path):
                return presentation
        self.append(Presentation(self.office, path))
        return self[-1]


class PowerPoint:
    layouts = ("GRIM Azimuth 3x2", "GRIM Frequency Sweep")
    title = {}      # the layouts have no title placeholder
    width = 960.0

    def __init__(self):
        self.opened, self.file_was_there, self.fault = [], [], ""
        self.Presentations = Presentations(self)


class OpenTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()
        self.scratch = self.folder / "scratch"
        self.scratch.mkdir()
        self.template = self.folder / "Team template.pptx"
        shutil.copyfile(DEFAULT_POWERPOINT_TEMPLATE, self.template)
        self.before = self.template.read_bytes()
        self.output = self.folder / "report.pptx"
        self.office = PowerPoint()
        for change in (patch.object(tempfile, "tempdir", str(self.scratch)),
                       patch.object(result_storage, "_WORKING_FOLDER", None),
                       patch.object(report.PowerPointComBridge, "_new_application", lambda bridge: (self.office, False))):
            change.start()
            self.addCleanup(change.stop)
        # The user has the template open and has added a slide without saving.
        self.users = self.office.Presentations.Open(self.template)
        self.users.Slides.append(Slide(self.users.Slides, "unsaved work"))
        self.office.opened.clear()
        self.tab = PptWorkspace()
        self.addCleanup(self.tab.deleteLater)
        self.addCleanup(self.tab.dispose)
        azimuths = np.arange(-10.0, 11.0)
        self.tab.set_dataset_catalog([DatasetCatalogEntry("a", "A", RcsGrid(
            azimuths, [0.0], [10.0], ["VV"], rcs_power=np.full((21, 1, 1, 1), 0.01)))])
        self.tab.template_edit.setText(str(self.template))
        self.tab.output_edit.setText(str(self.output))
        self.assertTrue(self.tab.build_preview(), self.tab.last_error)

    def run_job(self, start):
        self.scratch_before = set(self.scratch.iterdir())   # the preview's images
        start()
        self.assertTrue(self.tab.job_is_running(), self.tab.last_error)
        deadline = time.monotonic() + 30.0
        while self.tab.job_is_running() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.001)
        self.assertFalse(self.tab.job_is_running(), "the job did not end")

    def assert_users_template_is_untouched(self):
        self.assertEqual(list(self.office.Presentations), [self.users],
                         "only the user's presentation may stay open, and it must")
        self.assertEqual([slide.name for slide in self.users.Slides], ["example 1", "example 2", "unsaved work"])
        self.assertEqual(self.users.Saved, 0, "PowerPoint must still ask the user to save")
        self.assertEqual(self.template.read_bytes(), self.before)

    def assert_copy_was_used(self, parent):
        self.assertEqual(len(self.office.opened), 1)
        copy = self.office.opened[0]
        self.assertTrue(copy.is_relative_to(parent), copy)
        self.assertEqual(copy.suffix, self.template.suffix)
        self.assertEqual(self.office.file_was_there, [True], "the copy must stay until PowerPoint has closed it")
        self.assert_nothing_left_behind(parent)

    def assert_nothing_left_behind(self, parent):
        self.assertEqual(set(parent.iterdir()) - self.scratch_before, set(), "GRIM must delete its copy")

    def test_check(self):
        self.run_job(self.tab._check_presentation)
        self.assertIn("PowerPoint is available.", self.tab.status_label.text())
        self.assert_users_template_is_untouched()
        self.assert_copy_was_used(self.scratch)

    def test_check_tells_if_the_plots_would_cover_the_title(self):
        # Left, top, width and height in points. GRIM's legend starts at 75.6.
        for name, place, covered in (("above", (36, 10, 888, 64), False), ("Office Theme", (66, 28.75, 828, 104.4), True),
                                     ("below the plots", (36, 510, 888, 25), False), ("at the side", (0, 20, 50, 500), False)):
            self.office.title = {"Title": SimpleNamespace(**dict(zip(("Left", "Top", "Width", "Height"), place)))}
            with self.subTest(name):
                self.run_job(self.tab._check_presentation)
                shown = self.tab.status_label.text()
                self.assertIn("PowerPoint is available.", shown)
                self.assertEqual("would cover part of the title box" in shown, covered, shown)
        self.office.title = {"Title": SimpleNamespace(Left=66, Top=28.75, Width=828, Height=104.4)}
        self.run_job(self.tab._check_presentation)
        self.assertIn("start 1.05 in from the top, and the box reaches down to 1.85 in", self.tab.status_label.text())

    def test_check_tells_if_the_title_box_does_not_wrap(self):
        for wraps, told in ((-1, False), (0, True), (None, False)):     # msoTrue, msoFalse, unknown
            frame = SimpleNamespace() if wraps is None else SimpleNamespace(WordWrap=wraps)
            self.office.title = {"Title": SimpleNamespace(Left=36, Top=10, Width=888, Height=64, TextFrame=frame)}
            with self.subTest(wraps=wraps):
                self.run_job(self.tab._check_presentation)
                shown = self.tab.status_label.text()
                self.assertIn("PowerPoint is available.", shown)
                self.assertEqual("GRIM Azimuth 3x2, the title box doesn't wrap its text" in shown, told, shown)

    def test_export_tells_if_a_title_leaves_its_box(self):
        def shape(*_place):
            made = plain()
            text = made.TextFrame.TextRange
            made.Left, made.Top, made.Width, made.Height = 50.0, 20.0, 300.0, 36.0
            text.BoundLeft, text.BoundTop, text.BoundWidth, text.BoundHeight = 50.0, 20.0 + top, width, 26.0
            return made

        plain = Slide.shape
        for width, top, told in ((300.0, 0.0, False), (448.8, 0.0, True), (300.0, 10.0, False), (300.0, 16.0, True)):
            with self.subTest(width=width, top=top), patch.object(Slide, "shape", staticmethod(shape)):
                self.output.unlink(missing_ok=True)
                self.run_job(self.tab.export_report)
                shown = self.tab.status_label.text()
                self.assertIn(f"PowerPoint report saved: {self.output}", shown)
                self.assertEqual("the title on slide 1 runs past the title box of the template" in shown, told, shown)

    def test_a_new_presentation_that_refuses_its_size_is_closed(self):
        """It has no window, so nobody else could close it."""
        class Setup:
            def __setattr__(self, name, value):
                if name == refused:
                    raise OSError(f"{name} refused")

        def add(**_options):
            made = Presentation(self.office, self.folder / "new.pptx")
            made.PageSetup = Setup()
            if stays:
                made.Close = Mock(side_effect=OSError("Close refused"))
            self.office.Presentations.append(made)
            return made

        self.tab.template_edit.clear()
        self.assertTrue(self.tab.build_preview(), self.tab.last_error)
        self.office.Presentations.Add = add
        for refused, stays in (("SlideWidth", False), ("SlideHeight", False), ("SlideHeight", True)):
            with self.subTest(refused=refused, stays=stays):
                self.run_job(self.tab.export_report)
                self.assertIn(f"{refused} refused", self.tab.last_error)
                self.assertFalse(self.output.exists())
                self.assertEqual(self.office.Presentations[1:] != [], stays)
                self.assertEqual(self.office.Presentations[0], self.users)

    def test_check_without_a_template(self):
        """The two layout names stay in their fields, but nothing uses them."""
        self.tab.template_edit.clear()
        self.assertTrue(self.tab.azimuth_layout_edit.text())
        self.run_job(self.tab._check_presentation)
        self.assertEqual(self.tab.status_label.text(), "PowerPoint is available. Generic widescreen presentation.")

    def test_check_and_export_agree_on_widescreen(self):
        for width, wide in ((960, True), (958, False), (720, False)):
            template = self.folder / f"{width}.pptx"
            with zipfile.ZipFile(self.template) as source, zipfile.ZipFile(template, "w") as copy:
                for name in source.namelist():
                    data = source.read(name)
                    if name == "ppt/presentation.xml":
                        data, count = re.subn(rb'(<p:sldSz [^>]*cx=")\d+', rb"\g<1>%d" % (width * 12700), data)
                        self.assertEqual(count, 1)
                    copy.writestr(name, data)
            self.tab.template_edit.setText(str(template))
            for start, done in ((self.tab._check_presentation, "PowerPoint is available."),
                                (self.tab.export_report, "PowerPoint report saved")):
                with self.subTest(width=width, start=start.__name__), \
                        patch.object(self.office, "width", width), \
                        patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
                    self.tab.build_preview()
                    self.run_job(start)
                    shown = self.tab.status_label.text()
                    self.assertEqual(done in shown, wide, shown)
                    self.assertEqual("16:9" in shown, not wide, shown)

    def test_check_that_finds_a_fault(self):
        self.office.layouts = ()
        self.run_job(self.tab._check_presentation)
        self.assertIn("PowerPoint export unavailable", self.tab.status_label.text())
        self.assert_users_template_is_untouched()
        self.assert_copy_was_used(self.scratch)

    def test_export(self):
        self.run_job(self.tab.export_report)
        self.assertIn("PowerPoint report saved", self.tab.status_label.text())
        self.assertEqual(self.output.read_text(encoding="utf-8"), "report", "the report has only GRIM's slide")
        self.assert_users_template_is_untouched()
        self.assert_copy_was_used(self.scratch)

    def test_failed_export(self):
        self.office.fault = "The disk is full."
        self.run_job(self.tab.export_report)
        self.assertIn("The disk is full.", self.tab.last_error)
        self.assertFalse(self.output.exists())
        self.assert_users_template_is_untouched()
        self.assert_copy_was_used(self.scratch)

    def test_copy_follows_the_working_folder(self):
        for start in (self.tab._check_presentation, self.tab.export_report):
            with self.subTest(start.__name__):
                self.office.opened.clear()
                self.office.file_was_there.clear()
                chosen = self.folder / start.__name__
                with patch.object(result_storage, "_WORKING_FOLDER", str(chosen)):
                    self.run_job(start)
                self.assert_users_template_is_untouched()
                self.assert_copy_was_used(chosen)

    def test_unreadable_template(self):
        with patch.object(report.shutil, "copyfile", side_effect=PermissionError(13, "Permission denied")):
            self.run_job(self.tab.export_report)
        self.assertIn("Team template.pptx", self.tab.last_error)
        self.assertIn("Permission denied", self.tab.last_error)
        self.assertEqual(self.office.opened, [])
        self.assert_nothing_left_behind(self.scratch)

    def test_full_disk_names_the_folder(self):
        with patch.object(report.shutil, "copyfile", side_effect=OSError(28, "No space left on device")):
            self.run_job(self.tab.export_report)
        self.assertIn(f"Team template.pptx to {self.scratch}: No space left on device", self.tab.last_error)

    def test_cleaning_up_cannot_lose_a_finished_report(self):
        exists = Path.exists

        def unreachable(path, *args, **options):
            if "template-" in path.name:
                raise OSError(59, "An unexpected network error occurred")
            return exists(path, *args, **options)

        with patch.object(Path, "exists", unreachable):
            self.run_job(self.tab.export_report)
        self.assertIn("PowerPoint report saved", self.tab.status_label.text())
        self.assertTrue(self.output.is_file())

    def test_copy_that_powerpoint_releases_late(self):
        remove, tries = shutil.rmtree, []

        def held(path, *args, **options):
            if "template" in Path(path).name:
                tries.append(path)
                if len(tries) < 3:
                    return
            remove(path, *args, **options)

        with patch.object(report.shutil, "rmtree", held):
            self.run_job(self.tab._check_presentation)
        self.assertEqual(len(tries), 3)
        self.assert_copy_was_used(self.scratch)


if __name__ == "__main__":
    unittest.main()
