"""The picture of the layers and the one-line labels can be read at any size."""
import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
try:
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QImage, QPainter
    from PySide6.QtWidgets import QApplication
    from ibc import ui
    from ibc.compute import LayerConfig
    from ibc.ui_controls import ElidedLabel
except ImportError:
    ui = None


def bulk(inches):
    return LayerConfig(inches, False, '', '', 0.0, material_source='constant', constant_eps_real=4.0)


def sheet(ohms):
    return LayerConfig(0.0, False, '', '', 0.0, is_sheet=True, sheet_resistance=ohms)


@unittest.skipIf(ui is None, 'PySide6 is not installed')
class LayerPicture(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])

    def draw(self, layers, height):
        texts, lines = [], []

        class Recorder(QPainter):
            def drawText(self, rect, flags, text):
                texts.append((self.boundingRect(rect, int(flags), text), text))
                super().drawText(rect, flags, text)

            def drawLine(self, start, end):
                lines.append(QRectF(start, end).normalized().adjusted(0, -1, 0, 1))
                super().drawLine(start, end)
        self.gui.layers = layers
        self.gui.layer_preview.resize(320, height)
        picture = QImage(320, height, QImage.Format.Format_RGB32)
        painter = Recorder(picture)
        painter.setFont(self.gui.layer_preview.font())
        self.gui._draw_layer_preview(painter)
        painter.end()
        return texts, lines

    def test_no_label_covers_another_one_or_lies_on_a_line(self):
        self.gui = ui.ImpedanceGui()
        self.addCleanup(self.gui.deleteLater)
        stack = [sheet(500), bulk(0.02), sheet(300), sheet(250), bulk(0.05), sheet(100), bulk(0.3), bulk(0.001), sheet(77)]
        for layers, height in ((stack, 340), (stack, 250), ([sheet(377)], 250), (stack*3, 250)):
            with self.subTest(layers=len(layers), height=height):
                texts, lines = self.draw(layers, height)
                if len(layers) < 10:
                    self.assertEqual(len(texts), 2 + len(layers))
                    self.assertEqual(sum('SHEET' in text for _, text in texts), sum(layer.is_sheet for layer in layers))
                rows = [rect.adjusted(0, 0.15*rect.height(), 0, -0.15*rect.height()) for rect, _ in texts]
                for i, row in enumerate(rows):
                    self.assertFalse(any(row.intersects(other) for other in rows[i + 1:] + lines), texts[i][1])

    def test_each_sheet_has_its_line_beside_its_label(self):
        self.gui = ui.ImpedanceGui()
        self.addCleanup(self.gui.deleteLater)
        for layers in ([sheet(500), sheet(377), sheet(100)], [sheet(500), bulk(0.1), sheet(300), sheet(77)]):
            texts, lines = self.draw(layers, 340)
            labels = [rect.center().y() for rect, text in texts if 'SHEET' in text]
            self.assertEqual(len(lines), 2*len(labels))  # left and right of the label
            for i, line in enumerate(lines):
                self.assertAlmostEqual(line.center().y(), labels[i//2], delta=1.0)
            if len(labels) == len(layers):  # sheets alone share the height
                self.assertAlmostEqual(labels[1] - labels[0], labels[2] - labels[1], delta=1.0)

    def test_a_label_without_room_shows_dots_and_has_its_text_in_the_tooltip(self):
        label = ElidedLabel('Exported 1,801 rows: a folder with a long name/coating.csv')
        self.addCleanup(label.deleteLater)
        self.assertEqual(label.minimumSizeHint().width(), 0)
        for width, tooltip in ((900, ''), (120, label.text()), (900, '')):
            label.resize(width, 20)
            label.grab()
            self.assertEqual(label.toolTip(), tooltip)


if __name__ == '__main__':
    unittest.main()
