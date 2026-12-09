from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import sys

from PySide6.QtCore import Qt, qVersion
from PySide6.QtGui import QTextDocument
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit, QMessageBox

root = Path(sys.argv[1]).resolve()
corrected = sys.argv[2] == "corrected"
sys.path[:0] = [str(root / "tools/GHOST"), str(root)]
from ghost_backend.ui.geometry import GeometryTab

source = """Title: Segment labels
Segment: old first 2
properties: 2 -20 0 0 0
0 0 0 1
Segment: "second <b> &  side 2" 2
properties: 2 -15 0 0 0
0 1 0.01 1
IBCS_Resistances:
Dielectrics:
"""

def tooltip_text(item):
    document = QTextDocument()
    document.setHtml(item.toolTip())
    return document.toPlainText()


def load(widget, path):
    with patch.object(QFileDialog, "getOpenFileName", return_value=(str(path), "")), patch.object(
            QMessageBox, "information", return_value=QMessageBox.Ok):
        assert widget.load_geo()

def values(widget):
    return [(item.name, item.seg_type, item.properties, item.x, item.y) for item in widget.segments]

app = QApplication([])
with TemporaryDirectory() as temp:
    directory = Path(temp)
    inp = directory / "input.geo"
    out = directory / "saved.geo"
    inp.write_text(source, encoding="utf-8")
    window = GeometryTab()
    window.resize(950, 700)
    window.show()
    load(window, inp)
    app.processEvents()
    table = window.table
    names = [table.item(row, 0).text() for row in range(table.rowCount())]
    assert names == ["old first", "second <b> &  side 2"]
    first = table.item(0, 0)
    original = values(window)
    if corrected:
        assert names[0] == tooltip_text(first)
        assert names[1] == tooltip_text(table.item(1, 0))
    table.setCurrentItem(first)
    table.editItem(first)
    app.processEvents()
    editor = table.findChild(QLineEdit)
    assert editor is not None
    editor.selectAll()
    new_name = "Upper skin panel number 12"
    QTest.keyClicks(editor, new_name)
    QTest.keyClick(editor, Qt.Key_Return)
    app.processEvents()
    assert table.rowCount() == 2
    assert first.text() == new_name
    assert values(window) == [(new_name, *original[0][1:]), original[1]]
    print("Qt", qVersion(), "width", table.columnWidth(0), "row height", table.rowHeight(0),
          "row hint", table.sizeHintForRow(0), "wrap", table.wordWrap(), "tooltip", first.toolTip())
    if corrected:
        assert not table.wordWrap()
        assert new_name == tooltip_text(first)
        assert window.validation_results.wordWrap()
    else:
        assert table.wordWrap()
        assert table.fontMetrics().horizontalAdvance(new_name) > table.columnWidth(0)
        assert not first.toolTip()
    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(out), "")), patch.object(
            QMessageBox, "information", return_value=QMessageBox.Ok):
        assert window.save_geo()
    headers = [line for line in out.read_text(encoding="utf-8").splitlines() if line.startswith("Segment:")]
    assert headers == ['Segment: "Upper skin panel number 12" 2', 'Segment: "second <b> &  side 2" 2'], headers
    other = GeometryTab()
    load(other, out)
    assert values(other) == values(window)
    assert other.table.rowCount() == 2
    if corrected:
        assert new_name == tooltip_text(other.table.item(0, 0))
        assert names[1] == tooltip_text(other.table.item(1, 0))
    print("Reopened both names and all coordinate and material values intact.", headers)
    other.close()
    window.close()
