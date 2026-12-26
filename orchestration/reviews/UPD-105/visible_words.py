"""Every text of every tab, menu, tooltip and list in the open window, searched for spellings that are not US English; FREDDY's dialog with a recipe saved earlier;
and Assembly's angle boxes.

    visible_words.py [CHECKOUT] [PICTURE_FOLDER]
"""
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'checks'))
more = sys.argv[1:]
if more and (Path(more[0]) / 'GRIM_Backend').is_dir():
    tree = Path(more.pop(0)).resolve()
    sys.path[:0] = [str(tree), str(tree / 'tools' / 'GHOST')]
from probe_kit import leave
from us_english import PHRASES, SPLIT, american
from PySide6 import QtCore, QtGui, QtWidgets
from PySide6.QtTest import QTest

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
folder = Path(more[0]) if more else None


def settle(seconds=.3):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        app.processEvents()
        time.sleep(.01)


def texts(top):
    for thing in [top, *top.findChildren(QtCore.QObject)]:
        for name in ('text', 'toolTip', 'statusTip', 'whatsThis', 'title', 'windowTitle', 'placeholderText', 'toPlainText', 'accessibleName', 'suffix', 'prefix', 'specialValueText'):
            get = getattr(thing, name, None)
            if callable(get):
                try:
                    said = get()
                except (TypeError, RuntimeError):
                    continue
                if isinstance(said, str) and said.strip():
                    yield type(thing).__name__ + '.' + name, said
        if isinstance(thing, QtWidgets.QComboBox):
            for k in range(thing.count()):
                yield 'list', thing.itemText(k)
                tip = thing.itemData(k, QtCore.Qt.ItemDataRole.ToolTipRole)
                if isinstance(tip, str):
                    yield 'list tooltip', tip
        if isinstance(thing, QtWidgets.QTabWidget):
            for k in range(thing.count()):
                yield 'tab', thing.tabText(k)
                yield 'tab tooltip', thing.tabToolTip(k)
        if isinstance(thing, (QtWidgets.QTableView, QtWidgets.QTreeView)) and thing.model() is not None:
            model, header = thing.model(), thing.horizontalHeader() if isinstance(thing, QtWidgets.QTableView) else thing.header()
            for role in (QtCore.Qt.ItemDataRole.DisplayRole, QtCore.Qt.ItemDataRole.ToolTipRole):
                for k in range(min(header.count(), 60)):
                    said = model.headerData(k, QtCore.Qt.Orientation.Horizontal, role)
                    if isinstance(said, str):
                        yield 'table title', said


def look(name, top):
    seen = {(where, said) for where, said in texts(top)}
    bad = [(where, said) for where, said in seen if american(said) != said or PHRASES.search(said)]
    print('WRONG' if bad else 'right', f'{name}: {len(seen)} different texts, {len(bad)} with another spelling', flush=True)
    for where, said in bad[:20]:
        print('   ', where, sorted({word for word in SPLIT.findall(said) if american(word) != word} | {found.group() for found in PHRASES.finditer(said)}), said[:160].replace('\n', ' '))


from GRIM_Backend.ui.app import GrimCutWindow
window = GrimCutWindow(settings=QtCore.QSettings(str(Path(os.environ.get('WORK') or tempfile.mkdtemp()) / 'grim.ini'), QtCore.QSettings.Format.IniFormat))
window.resize(1600, 900)
window.show()
settle(1)
tabs = max(window.findChildren(QtWidgets.QTabWidget), key=lambda one: one.width() * one.height() if one.isVisible() else 0)
for k in range(tabs.count()):
    tabs.setCurrentIndex(k)
    settle(1.5)
    look('tab ' + tabs.tabText(k), tabs.widget(k))
look('whole window', window)

MixComponentDialog = next(module.MixComponentDialog for name, module in list(sys.modules.items()) if name.endswith('ibc.ui_dialogs'))
for word in ('fibre', 'fiber', 'Fibre'):
    dialog = MixComponentDialog(None, initial=dict(file='', parts=30., min=0., max=100., density=0., units='volume_percent', shape=word, aspect=40., orientation='in-plane'))
    dialog.show()
    settle(.3)
    shown = dialog.shape_combo.currentText()
    print('right' if (shown, dialog.aspect_edit.text(), dialog.orientation_combo.currentText()) == ('Fibers', '40', 'In the layer plane') else 'WRONG',
          f'recipe with shape {word!r} shows', shown, dialog.aspect_edit.text(), dialog.orientation_combo.currentText(), flush=True)
    if folder and word == 'fibre':
        folder.mkdir(exist_ok=True)
        dialog.grab().save(str(folder / 'mix_component.png'))
        look('Mix Component', dialog)
    dialog.close()

from GRIM_Backend.assembly.interference_page import _StoredAngle
from GRIM_Backend.assembly.response_comparison import _AngleBox
for kind in (_AngleBox, _StoredAngle):
    for value in (47.5, 147.1234, -179.9999, 0., 359.5):
        box = kind()
        box.setDecimals(4)
        box.setRange(-720., 720.)
        box.setSuffix('\u00b0')
        box.show()
        box.setValue(value)
        shown = box.text()
        QTest.keyClick(box, QtCore.Qt.Key.Key_Return)
        entered = box.value()
        box.setValue(1.)
        box.selectAll()
        QTest.keyClicks(box, f'{value:.7g}')
        QTest.keyClick(box, QtCore.Qt.Key.Key_Return)
        good = shown == f'{value:.7g}\u00b0' and entered == value and box.value() == value
        print('right' if good else 'WRONG', kind.__name__, value, 'shown', shown.replace('\u00b0', ' deg'), '| Enter alone', entered, '| typed', box.value(), flush=True)
        box.close()
leave(0)
