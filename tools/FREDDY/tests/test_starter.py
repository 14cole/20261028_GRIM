"""The Windows starter opens FREDDY only if its import check passes."""
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

try:
    import PySide6
except ImportError:
    PySide6 = None
FREDDY = Path(__file__).resolve().parents[1]


@unittest.skipIf(PySide6 is None, 'PySide6 is not installed')
class Starter(unittest.TestCase):
    def test_import_check(self):
        lines = re.findall(r'-c "([^"]+)"', (FREDDY/'Launch_FREDDY_GUI.bat').read_text(encoding='utf-8'))
        self.assertEqual(len(lines), 2)  # py.exe and python.exe
        self.assertEqual(lines[0], lines[1])
        run = subprocess.run([sys.executable, '-c', lines[0]], cwd=FREDDY, capture_output=True, text=True,
                             env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}, timeout=120)
        self.assertEqual(run.returncode, 0, run.stderr)


if __name__ == '__main__':
    unittest.main()
