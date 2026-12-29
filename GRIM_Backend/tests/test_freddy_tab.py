"""Check what the FREDDY tab hands to the GHOST tab."""
import sys
from unittest.mock import patch

from PySide6.QtWidgets import QMessageBox

from GRIM_Backend.integrations import freddy
from test_plot_window import WindowTestCase


class FreddyTab(WindowTestCase):
    def setUp(self):
        super().setUp()
        self.tab = self.window.freddy_integration
        self.window.main_tabs.setCurrentWidget(self.tab)
        self.gui = self.tab.workspace
        self.attached = []
        self.tab.attach_to_ghost_requested.disconnect()
        self.tab.attach_to_ghost_requested.connect(lambda kind, path: self.attached.append((kind, path)))

    def attach(self, answer):
        """The question that was asked, if any, and what GHOST received."""
        self.attached.clear()
        with patch.object(freddy.QMessageBox, "question", return_value=answer) as question:
            self.tab.attach_to_ghost_button.click()
        return question.call_args[0][2] if question.called else "", list(self.attached)

    def test_an_ibc_of_earlier_layers_is_not_attached_unasked(self):
        gui, path = self.gui, self.folder / "coating.csv"
        layer = sys.modules[type(gui).__module__].LayerConfig(
            0.1, False, "", "", 0.0, material_source="constant", constant_eps_real=4.0, constant_eps_imag=-1.2)
        gui.layers = [layer]
        gui.f_step_var.set("1")
        gui._refresh_layers()
        gui._compute_impedance()
        self.assertTrue(self.wait(lambda: not gui.job_is_running()))
        gui.analysis_panels["Impedance"].result.export.write([path])
        gui._publish_nominal_artifact("ibc", path, gui.analysis_panels["Impedance"].result.setup)
        file = [("ibc", str(path.resolve()))]
        self.assertEqual(self.attach(QMessageBox.No), ("", file))
        layer.thickness_in = 0.215
        question, attached = self.attach(QMessageBox.No)
        self.assertIn("have changed since 'coating.csv' was computed", question)
        self.assertEqual(attached, [])
        self.assertEqual(self.attach(QMessageBox.Yes)[1], file)
        path.write_text(path.read_text() + "19e9,1,0\n")
        question, attached = self.attach(QMessageBox.No)
        self.assertIn("have changed since 'coating.csv' was computed", question)
        self.assertIn("'coating.csv' has changed since FREDDY exported it", question)
        self.assertEqual(attached, [])
        gui._publish_nominal_artifact("material", path)  # a mixed material has no layers
        self.assertEqual(self.attach(QMessageBox.No), ("", [("material", file[0][1])]))
        gui._publish_nominal_artifact("material", path, limit="The particles lie in the layer plane.")
        question, attached = self.attach(QMessageBox.No)
        self.assertIn("'coating.csv' hold at normal incidence only", question)
        self.assertEqual(attached, [])
        self.assertEqual(self.attach(QMessageBox.Yes)[1], [("material", file[0][1])])
