"""No white line at the edges of a plot when Windows scales the screen."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

# Qt reads the scaling once, when it starts. So every scaling needs a program of its own.
PROGRAM = '''
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
import numpy as np
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QMainWindow
from GRIM_Backend.ui.palette import APPLICATION_PALETTES
from GRIM_Backend.ui.theme import build_qss

app = QApplication([])
window, canvas = QMainWindow(), FigureCanvasQTAgg(Figure(facecolor="black"))
window.setCentralWidget(canvas)
window.setStyleSheet(build_qss(APPLICATION_PALETTES["Dark"]))
window.show()
for size in range(300, 308):
    window.resize(size, size)
    app.processEvents()
    image = window.grab(canvas.geometry()).toImage().convertToFormat(QImage.Format.Format_RGB888)
    width, height = image.width(), image.height()
    points = np.frombuffer(image.constBits(), np.uint8).reshape(height, -1)[:, :3 * width].reshape(height, width, 3)
    for side, line in dict(left=points[:, 0], right=points[:, -1], top=points[0], bottom=points[-1]).items():
        if np.median(line) > 128:
            print("white line:", side, "at", size)
print("checked")
'''


class PlotEdges(unittest.TestCase):
    def test_no_white_line_at_any_scaling(self):
        for scale in ("1", "1.25", "1.5", "1.75"):
            with self.subTest(scale=scale):
                run = subprocess.run(
                    [sys.executable, "-W", "ignore", "-c", PROGRAM], cwd=Path(__file__).parents[2],
                    env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "QT_SCALE_FACTOR": scale},
                    capture_output=True, text=True, timeout=120)
                self.assertEqual(run.stdout.split("\n"), ["checked", ""], run.stderr)


if __name__ == "__main__":
    unittest.main()
