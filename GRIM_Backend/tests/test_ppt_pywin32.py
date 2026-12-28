"""Check that GRIM starts, and reaches PowerPoint, when the small file that pywin32 keeps is damaged."""
import os
from pathlib import Path
import pickle
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from GRIM_Backend.reports import powerpoint

ROOT = Path(__file__).resolve().parents[2]
# The parts of pywin32 that matter here, put together and reading their file as pywin32 312 does.
STAND_IN = {
    "pythoncom.py": "",
    "win32com/__init__.py": "import os\n__gen_path__ = os.environ['STAND_IN_GEN_PY']\n",
    "win32com/client/__init__.py": "from . import dynamic, gencache\n",
    "win32com/client/build.py": "",
    "win32com/client/dynamic.py": "import win32com.client\nfrom . import build\n",
    "win32com/client/gencache.py": """
import os, pickle, win32com
FILE = os.path.join(win32com.__gen_path__, "dicts.dat")
try:
    with open(FILE, "rb") as f:
        reader = pickle.Unpickler(f)
        version, known = reader.load(), reader.load()
except OSError:
    known = {}
    os.makedirs(win32com.__gen_path__, exist_ok=True)
    with open(FILE, "wb") as f:
        f.write(pickle.dumps(1) + pickle.dumps(known))
""",
}
INTACT = pickle.dumps(1) + pickle.dumps({"kept": 1})
DAMAGED = {"empty": b"", "half": INTACT[:12], "something else": b"garbage\n" * 20,
           "a missing module": pickle.dumps(1) + b"cno_such_module\nname\n."}


class DamagedFileTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        for name, text in STAND_IN.items():
            path = self.folder / "library" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.file = self.folder / "gen_py" / "dicts.dat"
        self.file.parent.mkdir()
        self.waits = []
        others = {name: module for name, module in sys.modules.items()
                  if name.split(".")[0] not in ("pythoncom", "win32com")}
        for change in (patch.dict(sys.modules, others, clear=True),
                       patch.object(sys, "path", [str(self.folder / "library"), *sys.path]),
                       patch.object(sys, "dont_write_bytecode", True),
                       patch.dict(os.environ, STAND_IN_GEN_PY=str(self.file.parent)),
                       patch.object(powerpoint.time, "sleep", self.waits.append)):
            change.start()
            self.addCleanup(change.stop)

    def load(self):
        for name in [name for name in sys.modules if name.split(".")[0] in ("pythoncom", "win32com")]:
            del sys.modules[name]
        return powerpoint.load_pywin32()

    def assert_loaded(self, loaded):
        pythoncom, win32com, problem = loaded
        self.assertEqual(problem, "")
        self.assertIs(pythoncom, sys.modules["pythoncom"])
        self.assertIs(win32com.client, sys.modules["win32com.client"])
        for part in ("build", "dynamic", "gencache"):       # nothing is left half loaded
            owner = win32com.client.dynamic if part == "build" else win32com.client
            self.assertIs(getattr(owner, part), sys.modules["win32com.client." + part])
        self.assertIs(win32com.client.build, sys.modules["win32com.client.build"])

    def test_an_intact_file_is_left_alone(self):
        self.file.write_bytes(INTACT)
        self.assert_loaded(self.load())
        self.assertEqual((self.file.read_bytes(), self.waits), (INTACT, []))

    def test_a_missing_file_is_written_by_pywin32(self):
        self.assert_loaded(self.load())
        self.assertTrue(self.file.is_file())

    def test_a_damaged_file_is_replaced(self):
        for name, content in DAMAGED.items():
            with self.subTest(name):
                self.file.write_bytes(content)
                self.assert_loaded(self.load())
                self.assertEqual(self.file.read_bytes(), pickle.dumps(1) + pickle.dumps({}))

    def test_a_file_that_another_program_is_writing_is_waited_for(self):
        self.file.write_bytes(b"")

        def finish(_seconds):
            self.waits.append(1)
            if len(self.waits) == 2:
                self.file.write_bytes(INTACT)

        with patch.object(Path, "unlink", side_effect=PermissionError(13, "In use")), \
                patch.object(powerpoint.time, "sleep", finish):
            self.assert_loaded(self.load())
        self.assertEqual(self.file.read_bytes(), INTACT)

    def test_a_file_that_another_program_has_just_removed(self):
        self.file.write_bytes(b"")
        remove = Path.unlink

        def removed_already(path, *args, **options):
            remove(path)
            raise FileNotFoundError(2, "No such file")

        with patch.object(Path, "unlink", removed_already):
            self.assert_loaded(self.load())

    def test_the_reason_is_told_if_nothing_helps(self):
        self.file.write_bytes(b"")
        with patch.object(Path, "unlink", side_effect=PermissionError(13, "In use")):
            pythoncom, win32com, problem = self.load()
        self.assertEqual((pythoncom, win32com), (None, None))
        self.assertRegex(problem, r"pywin32 could not be loaded \(EOFError: .*Restart GRIM")
        self.assertLessEqual(len(self.waits), 5)

    def test_without_pywin32(self):
        sys.path.remove(str(self.folder / "library"))
        with patch.dict(sys.modules, pythoncom=None):
            pythoncom, win32com, problem = powerpoint.load_pywin32()
        self.assertEqual((pythoncom, win32com), (None, None))
        self.assertIn("pywin32 is not installed", problem)

    def test_grim_starts(self):
        self.file.write_bytes(b"")
        path = os.pathsep.join((str(self.folder / "library"), str(ROOT)))
        done = subprocess.run(
            [sys.executable, "-B", "-c", "from GRIM_Backend.reports import image_imprinter, report\n"
             "print(report.win32com.client is image_imprinter.win32com.client)"],
            env=dict(os.environ, PYTHONPATH=path, QT_QPA_PLATFORM="offscreen"), cwd=self.folder,
            capture_output=True, text=True, timeout=120)
        self.assertEqual((done.returncode, done.stdout.strip()), (0, "True"), done.stderr[-600:])


if __name__ == "__main__":
    unittest.main()
