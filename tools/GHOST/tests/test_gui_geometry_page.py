"""The menus above the geometry and the texts in the table of segments.

    python -m unittest tests.test_gui_geometry_page      # from the GHOST folder
"""
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path[:0] = [str(Path(__file__).resolve().parents[n]) for n in (1, 3)]       # ghost_backend and GRIM_Backend

try:
    from matplotlib import get_data_path
    from PySide6.QtCore import QItemSelectionModel
    from PySide6.QtGui import QFontDatabase, QFontMetrics
    from PySide6.QtWidgets import QApplication, QMessageBox, QStyle, QStyleOptionComboBox, QToolButton
    from ghost_backend.ui import geometry
    from ghost_backend.ui.geometry_inspection import ChoiceMenu
except ImportError as error:
    raise unittest.SkipTest(f"The desktop interface is not installed: {error}")

SHELLS = """Title: shells
Segment: skin 2
properties: 2 0 1 0 0
-1 -1 -1 1
-1 1 1 1
1 1 1 -1
1 -1 -1 -1
Segment: outer 3
properties: 3 0 0 1 0
-2 -2 -2 2
-2 2 2 2
2 2 2 -2
2 -2 -2 -2
Segment: far 3
properties: 3 0 0 2 0
5 -2 5 2
5 2 6 0
6 0 5 -2
IBCS_Resistances:
1 constant 50 -10 50 -10
2 linear 10 0 20 5
3 steel.csv
4 thin_dielectric 0.01 2
Dielectrics:
1 4 -0.25 1 0
2 101.19 -11.875 1.5 -0.5
"""


class ChoiceMenus(unittest.TestCase):
    def test_choices(self):
        app = QApplication.instance() or QApplication([])
        menu, changes = ChoiceMenu("Zoom", [("Off", None), ("8x", 8), ("20x", 20)]), []
        menu.changed.connect(lambda: changes.append(menu.value()))
        self.assertIsNone(menu.value())
        for value in (20, 20, 8, None):
            menu.choose(value)
        self.assertEqual(changes, [20, 8, None])
        menu.choose(8)
        for steps, value in ((1, 20), (1, 20), (-1, 8), (-1, 8)):
            menu.step(steps)
            self.assertEqual(menu.value(), value)
        menu.set_choices([("Off", None), ("8x", 8), ("50x", 50)])
        self.assertEqual(menu.value(), 8)
        menu.set_choices([("Off", None), ("50x", 50)])
        self.assertIsNone(menu.value())
        self.assertEqual([action.text() for action in menu.actions() if not action.isSeparator()], ["Off", "50x"])
        self.assertIsNotNone(app)


class GeometryPage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        letters = QFontMetrics(cls.app.font())
        if letters.horizontalAdvance("i") == letters.horizontalAdvance("W"):
            # Windows gives Qt no fonts without a screen. Each letter is a wide box then.
            QFontDatabase.addApplicationFont(str(Path(get_data_path(), "fonts", "ttf", "DejaVuSans.ttf")))

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "shells.geo"
        self.path.write_text(SHELLS)
        self.path.with_name("steel.csv").write_text("frequency_hz,r_ohm,x_ohm\n1e9,5,5\n2e9,5,5\n")
        self.messages = []
        for kind in ("critical", "warning", "information"):
            box = patch.object(QMessageBox, kind, lambda parent, title, text, *_: self.messages.append(text))
            box.start()
            self.addCleanup(box.stop)
        self.page = geometry.GeometryTab()
        self.page.resize(1340, 620)
        self.page.show()
        self.addCleanup(self.page.close)
        with patch.object(geometry.QFileDialog, "getOpenFileName", lambda *_: (str(self.path), "")):
            self.page.load_geo()
        self.settle()

    def settle(self):
        for _ in range(5):
            self.app.processEvents()

    def texts(self, column):
        table = self.page.table
        return [table.cellWidget(row, column).currentText() for row in range(table.rowCount())]

    def test_loading_and_saving_open_no_window(self):
        with patch.object(geometry.QFileDialog, "getSaveFileName", lambda *_: (str(self.path), "")):
            self.page.save_geo()
        self.assertEqual(self.messages, [])
        self.assertIn("shells.geo", self.page.lbl_status.text())

    def test_the_plot_has_most_of_the_height(self):
        self.assertGreater(self.page.canvas.height(), 0.75 * self.page.height())
        menus = [button.text() for button in self.page.findChildren(QToolButton) if button.text() in ("View", "Measure")]
        self.assertEqual(menus, ["View", "Measure"])

    def test_view_menu(self):
        page = self.page
        page.normals_menu.choose("all")
        everything = len(page.normal_artists[0].U)
        page.table.selectRow(1)
        page.normals_menu.choose("selected")
        self.assertEqual((everything, len(page.normal_artists[0].U)), (11, 4))
        page.normals_menu.choose(None)
        self.assertEqual(page.normal_artists, [])

        page.material_menu.choose("d2")
        self.assertLess(page.segment_lines[0].get_alpha(), 0.5)
        page.action_faint_context.setChecked(False)
        self.assertEqual([line.get_visible() for line in page.segment_lines], [False, False, True])
        page.material_menu.choose(None)
        self.assertTrue(all(line.get_visible() for line in page.segment_lines))

        page.detail_menu.choose(20)
        page.canvas.draw()
        self.assertIn("20", page._detail_ax.get_title())
        page.detail_menu.choose(None)
        page.canvas.draw()
        self.assertIsNone(page._detail_ax)

        page.table.selectRow(2)
        page.action_fit_selected.trigger()
        self.assertGreater(page.canvas.ax.get_xlim()[0], 2)
        page.btn_fit_all.click()
        self.assertLess(page.canvas.ax.get_xlim()[0], -2)

    def test_measure_menu(self):
        page = self.page
        self.assertTrue(page.lbl_gap.isHidden())
        self.assertFalse(page.action_min_gap.isEnabled())
        for row in (0, 1):
            for column in (0, 2):
                page.table.item(row, column).setSelected(True)
        page.action_min_gap.trigger()
        end = time.monotonic() + 30
        while page._gap_worker is not None and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertIn("1 in", page.lbl_gap.text())
        self.assertFalse(page.lbl_gap.isHidden())
        page.action_clear_gap.trigger()
        self.assertTrue(page.lbl_gap.isHidden())
        page.action_measure_gap.setChecked(True)
        self.assertFalse(page.lbl_gap.isHidden())
        page.action_measure_gap.setChecked(False)
        self.assertTrue(page.lbl_gap.isHidden())

    def test_the_table_shows_types_and_materials(self):
        self.assertEqual(self.texts(1), ["2: Conductor", "3: Material / air", "3: Material / air"])
        self.assertEqual(self.texts(3), ["1: 50 \u2212 10j \u03a9", "None", "None"])
        self.assertEqual(self.texts(4), ["Air", "1: \u03b5 4 \u2212 0.25j", "2: \u03b5 101 \u2212 11.9j, \u03bc 1.5 \u2212 0.5j"])
        surfaces = self.page.table.cellWidget(0, 3)
        self.assertEqual([surfaces.itemText(i) for i in range(surfaces.count())],
                         ["None", "1: 50 \u2212 10j \u03a9", "2: 10 \u2026 20 + 5j \u03a9", "3: steel.csv", "4: 0.01 in, material 2"])

    def test_type_names_none_and_air_are_whole_in_a_narrow_window(self):
        table = self.page.table
        table.cellWidget(1, 1).setCurrentIndex(table.cellWidget(1, 1).findData("5"))
        self.page.resize(1000, 620)
        self.settle()
        for column, count in ((1, 5), (3, 1), (4, 1), (5, 1)):
            box = table.cellWidget(1, column)
            room = box.style().subControlRect(QStyle.CC_ComboBox, self.combo_style(box), QStyle.SC_ComboBoxEditField, box)
            for text in map(box.itemText, range(count)):
                self.assertGreaterEqual(room.width(), box.fontMetrics().horizontalAdvance(text), text)

    def test_the_label_of_the_y_axis_is_whole_in_a_narrow_window(self):
        self.page.resize(1000, 620)
        axes, picture = self.page.canvas.ax, self.page.canvas.fig.bbox
        for scale in (1, 0.02, 0.0002, 500, 1e6):
            self.path.write_text("".join(
                " ".join(f"{float(value) * scale:g}" for value in line.split()) + "\n"
                if len(line.split()) == 4 and not line[0].isalpha() and "constant" not in line and "thin" not in line
                else line for line in SHELLS.splitlines(keepends=True)))
            self.page.open_file(str(self.path))
            self.settle()
            self.page.canvas.draw()
            with self.subTest(scale=scale):
                self.assertGreaterEqual(axes.yaxis.label.get_window_extent().x0, 0)
                self.assertGreater(axes.get_window_extent().width, 0.6 * picture.width)
                view = axes.get_xlim(), axes.get_ylim()
                self.page.canvas.draw()
                self.assertEqual((axes.get_xlim(), axes.get_ylim()), view)
        self.page.segments[0].name = "a long name " * 9
        self.page.table.selectRow(0)
        self.page.canvas.draw()
        self.assertGreater(axes.get_window_extent().width, 0.6 * picture.width)

    def combo_style(self, combo):
        option = QStyleOptionComboBox()
        combo.initStyleOption(option)
        return option

    def test_a_second_material_shows_only_when_one_is_used(self):
        table = self.page.table
        title = table.horizontalHeaderItem(4).text
        self.assertEqual((table.isColumnHidden(5), title()), (True, "Material"))
        types = table.cellWidget(1, 1)
        types.setCurrentIndex(types.findData("5"))
        self.assertEqual((table.isColumnHidden(5), title()), (False, "Material +"))
        self.assertEqual([table.cellWidget(row, 5).isEnabled() for row in range(3)], [False, True, False])
        types.setCurrentIndex(types.findData("3"))
        self.assertEqual((table.isColumnHidden(5), title()), (True, "Material"))
        # A value that the type does not use stays in the file, so it stays in sight.
        self.page.segments[1].properties[4] = "2"
        self.page._refresh_segment_dropdowns()
        self.assertFalse(table.isColumnHidden(5))

    def test_the_status_counts_one_segment_as_one(self):
        page = self.page
        for rows, name in ((1, "1 segment"), (3, "3 segments")):
            page.table.clearSelection()
            for row in range(rows):
                page.table.selectionModel().select(page.table.model().index(row, 0),
                                                   QItemSelectionModel.Select | QItemSelectionModel.Rows)
            for action, text in ((page._reverse_selected_segments, f"{name} reversed."),
                                 (page._refine_selected_segments, f"Panels doubled on {name}.")):
                action()
                self.assertEqual(page.lbl_status.text(), text)


if __name__ == "__main__":
    unittest.main()
