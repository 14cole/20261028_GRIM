"""Shared pieces of these scripts: the exact answers and the tab driving of ../../checks/probes/probe_assembly.py.

`from kit import *` gives its helpers without running its steps. open_tab() adds the Assembly tab.
"""
import os
import pathlib
import sys

CHECK = pathlib.Path(__file__).resolve().parents[2] / 'checks/probes/probe_assembly.py'
sys.argv = [sys.argv[0], os.environ['TREE'], os.environ['WORK'] + '/out']
_lines = CHECK.read_text(encoding='utf-8').split('\n')


def _part(first, last):
    """Source of the check from the line that starts with first up to the one that starts with last."""
    begin = next(i for i, line in enumerate(_lines) if line.startswith(first))
    end = next(i for i, line in enumerate(_lines) if i > begin and line.startswith(last))
    return '\n'.join(_lines[begin:end])


def _run(first, last):
    exec(compile(_part(first, last), str(CHECK), 'exec'), globals())


_run('"""Assembly', '# --- features placed')
_run('ROD_RADIUS', "with p.step('rod wing')")
_run('def command(', "with p.step('recipes from")
_run('def settle(', "with p.step('open the tab'")
_run('def type_in(', 'def hand_truth')
sys.excepthook = sys.__excepthook__


def open_tab():
    """Open the main window on the Assembly tab. Returns the names the check uses for it."""
    _run("with p.step('open the tab'", "with p.step('a vehicle built")
    return panel, space


def problems():
    for item in p.problems:
        print('PROBLEM', item['where'], item['error'][:300])
    p.problems.clear()


def add_wing(root, tip, normal='up', mirror=False, files=('rod.geo',)):
    """Add one wing part (UPD-014) from root to tip, in metres."""
    p.files.append([p.work / name for name in files])
    panel.add_part_actions['wing'].trigger()
    page = panel.wing_page
    for column, point in ((1, root), (2, tip)):
        page.table.item(0, column).setText(', '.join(repr(float(v) / INCH) for v in point))
    page.table.cellWidget(0, 3).setCurrentText(normal)
    page.table.cellWidget(0, 3).lineEdit().editingFinished.emit()
    choose(page.geometry_units, 'meters')
    page.mirror.setChecked(mirror)
    settle()
