"""Assembly, "Suggest files from library folder…": does the result of the search appear?"""
import os, sys, time
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
tree = Path(os.environ.get('TREE') or sys.argv[1]).resolve()
sys.path[:0] = [str(tree), str(tree / 'tools/GHOST'), str(tree / 'tools/GHOST/tests')]
import unittest
import test_assembly_grim as T
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog


class Library(T.PanelGuidance):
    def runTest(self):
        table = next(w for w in self.panel.findChildren(T.panel_module.QWidget) if hasattr(w, '_suggest_library_folder'))
        folder = Path(self.dir) / 'library'
        folder.mkdir()
        (folder / 'ball.grim').write_bytes(b'x')
        table._required_ids = ('ball',)
        shown = []
        with patch.object(QFileDialog, 'getExistingDirectory', staticmethod(lambda *_, **__: str(folder))), \
                patch.object(QDialog, 'exec', lambda dialog: shown.append(dialog.windowTitle()) or QDialog.Rejected):
            table._suggest_library_folder()
            end = time.monotonic() + 15
            while getattr(table, '_library_scan', None) is not None and time.monotonic() < end:
                QApplication.processEvents()
                time.sleep(.01)
        print('search ended:', getattr(table, '_library_scan', None) is None, '| window with the result:', shown or 'never appears')


result = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, 'w')).run(unittest.TestSuite([Library()]))
for _, text in result.errors + result.failures:
    print(text[-600:])
sys.stdout.flush()
os._exit(0)
