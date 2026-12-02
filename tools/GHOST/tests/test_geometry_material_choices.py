"""Material isolation and normal labels should follow the current segment types."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

from ghost_backend.geometry.io import Segment, build_geometry_text
from ghost_backend.ui.geometry import GeometryTab


class GeometryMaterialChoicesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tab = GeometryTab()
        self.addCleanup(self.tab.deleteLater)
        self.addCleanup(self.tab.close)

    def load_types(self, *types):
        segments = [Segment(f"edge{i}", kind, [kind, "0", "0", "0", "0"], [1, 1], [i, i+1])
                    for i, kind in enumerate(types)]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profile.geo"
            path.write_text(build_geometry_text("profile", segments, [], []))
            with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")), \
                 patch.object(QMessageBox, "information", return_value=QMessageBox.Ok):
                self.assertTrue(self.tab.load_geo())

    def assert_pec_sides(self, back):
        tab = self.tab
        front_label, front_color, back_label, back_color = tab._segment_side_materials(tab.segments[0])
        self.assertEqual((front_label, front_color), ("air", tab._AIR_COLOR))
        self.assertEqual((back_label, back_color), (back, tab._PEC_COLOR if back == "PEC" else tab._AIR_COLOR))
        choices = tab.cmb_material_isolation
        self.assertEqual(choices.findData("PEC") >= 0, back == "PEC")

    def test_reload_mode_switch_and_type_edits_update_other_rows(self):
        self.tab.set_geometry_mode("bor")
        self.load_types("2", "2", "2")
        self.assert_pec_sides("PEC")
        self.load_types("2", "1", "2")
        self.assert_pec_sides("air")
        self.tab.set_geometry_mode("2d")
        self.assert_pec_sides("PEC")
        choices = self.tab.cmb_material_isolation
        choices.setCurrentIndex(choices.findData("PEC"))
        self.assertTrue(self.tab._inspection_row_matches(0))
        self.assertFalse(self.tab._inspection_row_matches(1))
        self.tab.set_geometry_mode("bor")
        self.assert_pec_sides("air")
        self.assertIsNone(choices.currentData())

        type_combo = self.tab.table.cellWidget(2, 1)
        type_combo.setCurrentIndex(type_combo.findData("3"))
        self.assert_pec_sides("PEC")
        type_combo.setCurrentIndex(type_combo.findData("2"))
        self.assert_pec_sides("air")

    def test_material_menu_does_linear_work_on_a_conductor(self):
        class CountingSegments(list):
            visits = 0

            def __iter__(self):
                for seg in super().__iter__():
                    self.visits += 1
                    yield seg

        self.tab.set_geometry_mode("bor")
        self.load_types(*(["2"] * 12))
        segments = CountingSegments(self.tab.segments)
        self.tab.segments = segments
        self.tab._refresh_material_choices()
        self.assertLessEqual(segments.visits, 2 * len(segments))
        self.assert_pec_sides("PEC")


if __name__ == "__main__":
    unittest.main()
