"""mutants.py CHECKOUT_TO_CHANGE [WORD]: do the tests notice when one part of the "Method" list is lost?

Changes one place at a time in a checkout that nobody else uses, runs seven tests of test_po_solver.py that have to do
with the method, and puts the file back. With WORD only the cases whose name has it.
"""
import os
import pathlib
import subprocess
import sys

tree = pathlib.Path(sys.argv[1]).resolve()
FILE = tree / "GRIM_Backend/po/workspace.py"
CASES = [
    ("nothing changed", "", ""),
    ("what was read of another mesh counts", "or survey.files != (str(Path(self.mesh.path()).expanduser()),):", "or False:"),
    ("the line isn't said", "                self._lost = method\n", "                pass\n"),
    ("the line never ends", '        self._lost, full = "", self.method.currentData() == "full_wave"', '        full = self.method.currentData() == "full_wave"'),
    ("another mesh doesn't end the line", '            self._looked_at, self._lost = self.mesh.path(), ""', "            self._looked_at = self.mesh.path()"),
    ("Use doesn't end the line", '        self._lost = ""\n        self.method.setCurrentIndex(', "        self.method.setCurrentIndex("),
    ("PO chosen where it stands already", "for signal in (self.method.currentIndexChanged, self.method.activated):", "for signal in (self.method.currentIndexChanged,):"),
    ("nothing is gray", "            item.setEnabled(not wrong)\n", ""),
    ("the reason isn't told", "            item.setToolTip(wrong or use)", "            item.setToolTip(use)"),
    ("the closed list has no tooltip", "        self.method.setToolTip(self.method.currentData(Qt.ItemDataRole.ToolTipRole))\n", ""),
    ("the wheel turns it", "        self.method = NoWheelComboBox(self)", "        from PySide6.QtWidgets import QComboBox\n        self.method = QComboBox(self)"),
    ("a run with GHOST is one by PO", 'round_body=method == "po_ghost",\n                     full_wave=full)', "round_body=False,\n                     full_wave=full)"),
    ("Full wave isn't kept for the next start", 'round_body=method == "po_ghost", full_wave=method == "full_wave",', 'round_body=method == "po_ghost", full_wave=False,'),
    ("GHOST isn't kept for the next start", 'round_body=method == "po_ghost", full_wave=method == "full_wave",', 'round_body=False, full_wave=method == "full_wave",'),
    ("Use enters PO", "self.method.findData(method_of(entries))", 'self.method.findData("po")'),
    ("the holes are said twice", 'if survey.open_parts and "holes" not in said:', "if survey.open_parts:"),
    ("a new survey tries PO first", 'full=self.method.currentData() == "full_wave"),', "full=False),"),
    ("the time leaves out GHOST", 'if method == "po_ghost" and survey.round_body:', "if False:"),
    ("the round body isn't outlined", 'self.method.currentData() == "po_ghost" and not rays', "False"),
    ("another method than that of Solve is solved", "            if method != self.method.currentData():", "            if False:"),
    ("the time of full wave isn't told", 'if not (self.method.currentData() == "full_wave" and survey is not None', "if not (False and survey is not None"),
    ("Advanced stays open to full wave", "            part.setEnabled(not full)", "            part.setEnabled(True)"),
]
TESTS = ["test_a_method_that_the_mesh_does_not_allow", "test_the_method_comes_back", "test_the_wheel_leaves_the_method",
         "test_ghost_solves_the_round_body", "test_solves_in_full_wave", "test_tries_only_the_method_that_is_chosen",
         "test_another_method_while_looks_are_tried"]
raw = FILE.read_bytes()
crlf = b"\r\n" in raw
text = raw.decode("utf-8").replace("\r\n", "\n")
for name, old, new in CASES:
    assert not old or text.count(old) == 1, (name, text.count(old))
for name, old, new in CASES:
    if len(sys.argv) > 2 and sys.argv[2] not in name:
        continue
    try:
        changed = text.replace(old, new) if old else text
        FILE.write_bytes((changed.replace("\n", "\r\n") if crlf else changed).encode("utf-8"))
        told = []
        for part in (TESTS[:3], TESTS[3:5], TESTS[5:]):
            runs = [(test, subprocess.Popen([sys.executable, "-W", "ignore", "-m", "unittest", "-q", f"GRIM_Backend.tests.test_po_solver.PoSolver.{test}"],
                                            cwd=tree, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                                            env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1"})) for test in part]
            for test, run in runs:
                said = run.communicate(timeout=300)[1]
                if run.returncode:
                    why = [line for line in said.splitlines() if "Error:" in line or line.startswith("AssertionError")]
                    told.append(f"{test}: {(why or ['?'])[0][:110]}")
        print(f"{name}: " + ("noticed by " + " | ".join(told) if told else "NOT NOTICED" if old else "all pass"), flush=True)
    finally:
        FILE.write_bytes(raw)
