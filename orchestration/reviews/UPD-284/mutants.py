"""mutants.py CHECKOUT_TO_CHANGE [WORD]: do the tests notice when one part of the two solver tabs is lost?

Changes one place at a time in a checkout that nobody else uses, runs the tests of test_po_solver.py that have to do with
the tabs, and puts the file back. With WORD only the cases whose name has it.
"""
import os
import pathlib
import subprocess
import sys

tree = pathlib.Path(sys.argv[1]).resolve()
PAGE, TAB, ENTRIES, APP = "po/workspace.py", "po/tab.py", "po/entries.py", "ui/app.py"
CASES = [
    ("nothing changed", PAGE, "", ""),
    ("both tabs keep the same entries", PAGE, '("full-wave", "po-solver") if full_wave else ("po-solver", "full-wave")', '("po-solver", "full-wave")'),
    ("each tab knows only its own runs", APP, "full_wave=True, solving=solving)", "full_wave=True)"),
    ("a tab that is not shown reads", PAGE, "        if not self.isVisible():\n            return\n        units, held", "        units, held"),
    ("a tab that is left goes on trying", PAGE, "            self._survey.hold()                 # the tab that is shown gets the computer\n", "            pass\n"),
    ("a tab that is not shown tries", PAGE, "if survey is not None and self.isVisible() and not self._solving.goes_on():", "if survey is not None and not self._solving.goes_on():"),
    ("tries beside a run", PAGE, "if survey is not None and self.isVisible() and not self._solving.goes_on():", "if survey is not None and self.isVisible():"),
    ("a new mesh is tried beside a run", PAGE, "units, held = self.units.currentData(), self._solving.goes_on()", "units, held = self.units.currentData(), False"),
    ("a run that begins doesn't stop a trial", PAGE, "        if self._solving.goes_on() and self._survey is not None:\n            self._survey.hold()\n", ""),
    ("the time doesn't come back after a run", PAGE, "        self._go_on()\n        self._solving.changed.emit()\n", "        self._go_on()\n"),
    ("the other tab's file is overwritten", PAGE, "if (page := self._solving.writes(str(output))) is not None:", "if (page := self._solving.writes(str(output))) is self:"),
    ("the proposed name is the other tab's file", PAGE, "        self.output.taken = self._solving.taken\n", "        self.output.taken = self.will_write\n"),
    ("only one run is stopped as GRIM closes", APP, "            for solver in solving:\n                solver.request_cancel()\n", "            solving[0].request_cancel()\n"),
    ("closing leaves the tab that is shown", APP, "            if self.main_tabs.currentWidget() not in solving:\n                self.main_tabs.setCurrentWidget(solving[0])", "            self.main_tabs.setCurrentWidget(solving[0])"),
    ("the look of the theme is missed by one tab", APP, '        for solver in getattr(self, "solver_tabs", ()):\n', '        for solver in getattr(self, "solver_tabs", ())[:1]:\n'),
    ("a tab opened later has the wrong theme", TAB, "        if self._palette is not None:\n            self.workspace.apply_application_palette(self._palette)\n        return True", "        return True"),
    ("Full Wave's result doesn't go to Assembly", APP, "            solver.use_in_assembly.connect(self._use_solved_body)\n", "            self.po_solver.use_in_assembly.connect(self._use_solved_body)\n"),
    ("Full Wave solves by PO", PAGE, 'round_body=self.method.currentData() == "po_ghost", full_wave=self._full)', 'round_body=self.method.currentData() == "po_ghost", full_wave=False)'),
    ("Full Wave takes bounces along", PAGE, "bounces=None if self._full else self.advanced.bounces(),", "bounces=self.advanced.bounces(),"),
    ("Use on the other tab's run changes the bounces", PAGE, "            self.method.setCurrentIndex(row)\n            self.advanced.set_bounces(entries[\"bounces\"])\n", "            self.method.setCurrentIndex(row)\n        self.advanced.set_bounces(entries[\"bounces\"])\n        if row >= 0:\n"),
    ("the next name is the other method's", ENTRIES, "        self._proposed = after\n", "        self._proposed = proposed\n"),
    ("the button is never gray", PAGE, "        self.mimic_button.setEnabled(offered and self._waiting is None)", "        self.mimic_button.setEnabled(self._waiting is None)"),
    ("the button works while Solve reads", PAGE, "        self.mimic_button.setEnabled(offered and self._waiting is None)", "        self.mimic_button.setEnabled(offered)"),
    ("a mesh that is gone is taken", PAGE, '            if not Path(last["mesh"]).expanduser().is_file():', "            if False:"),
    ("the colors stay behind", PAGE, '        self._look_at_files()\n        self.materials.repaint_as(last["paint"])\n', "        self._look_at_files()\n"),
    ("the folder stays behind", PAGE, '        if last["folder"] and Path(last["folder"]).is_dir():', "        if False:"),
    ("the coatings have to be agreed to again", PAGE, '        self._agreed = dict(last["agreed"])\n', ""),
    ("the button takes its own tab's entries", PAGE, 'if not (last := self._last(self._others)).get("mesh"):', 'if not (last := self._last(self._remembered)).get("mesh"):'),
    ("the setup is not kept as the tab is left", PAGE, "        self._remember()\n\n    def event(self, event):", "\n    def event(self, event):"),
    ("the new mesh isn't read after the button", PAGE, '        self._may_replace = None\n        self._look_at_files()\n        self.materials.repaint_as', "        self._may_replace = None\n        self.materials.repaint_as"),
]
TESTS = ["MainWindow.test_full_wave_has_a_tab_of_its_own", "MainWindow.test_runs_in_both_tabs", "MainWindow.test_only_the_tab_that_is_shown_reads_and_tries",
         "MainWindow.test_solves_between_ghost_and_assembly", "PoSolver.test_mimics_the_setup_of_the_other_tab", "PoSolver.test_a_result_of_the_other_tab",
         "PoSolver.test_solves_in_full_wave", "PoSolver.test_starts_again_with_the_last_entries", "PoSolver.test_a_material_keeps_its_color"]
held = {}
for name, file, old, _new in CASES:
    raw = (tree / "GRIM_Backend" / file).read_bytes()
    held[file] = raw, b"\r\n" in raw, raw.decode("utf-8").replace("\r\n", "\n")
    assert not old or held[file][2].count(old) == 1, (name, held[file][2].count(old))
missed = []
for name, file, old, new in CASES:
    if len(sys.argv) > 2 and sys.argv[2] not in name:
        continue
    raw, crlf, text = held[file]
    try:
        changed = text.replace(old, new) if old else text
        (tree / "GRIM_Backend" / file).write_bytes((changed.replace("\n", "\r\n") if crlf else changed).encode("utf-8"))
        told = []
        for part in (TESTS[:3], TESTS[3:6], TESTS[6:]):
            runs = [(test, subprocess.Popen([sys.executable, "-W", "ignore", "-m", "unittest", "-q", f"GRIM_Backend.tests.test_po_solver.{test}"],
                                            cwd=tree, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                                            env={**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONDONTWRITEBYTECODE": "1", "OPENBLAS_NUM_THREADS": "1"})) for test in part]
            for test, run in runs:
                try:
                    said = run.communicate(timeout=240)[1]
                except subprocess.TimeoutExpired:
                    run.kill()
                    run.communicate()
                    told.append(f"{test.split('.')[1]}: never ends")
                    continue
                if run.returncode:
                    why = [line for line in said.splitlines() if "Error:" in line or line.startswith("AssertionError")]
                    told.append(f"{test.split('.')[1]}: {(why or ['?'])[0][:110]}")
            if told and old:
                break                                       # noticed: the others need not run
        missed.extend([name] if old and not told else [])
        print(f"{name}: " + ("noticed by " + " | ".join(told) if told else "NOT NOTICED" if old else "all pass"), flush=True)
    finally:
        (tree / "GRIM_Backend" / file).write_bytes(raw)
print(f"=== {len(CASES) - 1} faults, {len(missed)} not noticed: {missed}")
