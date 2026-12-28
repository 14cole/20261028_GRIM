"""PO Solver tab: hide some blocks of a mesh, then choose another mesh. Every block of it has to be shown, without an error.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-078/another_mesh.py

Random use on Windows (seed 6628) ended in KeyError 'hull' in po/entries.py, _draw_eye.
"""
import faulthandler
import os
import shutil
import sys
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 170)), exit=True)
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtWidgets import QMessageBox
from hand import browse, drop, pause, read
from window import open_window, settle, work
from GRIM_Backend.tests.test_assembly_features import box, write_stl
from GRIM_Backend.tests.test_assembly_surface_files import CORNERS, QUADS, write_exodus

SIDES = [*QUADS, [4, 5, 6, 7]]

errors, wrong = [], 0
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))


def caught(kind, value, trace):
    names = [frame.name for frame in traceback.extract_tb(trace)]
    errors.append(f'{kind.__name__} {value} in ' + ' < '.join(names[:-6:-1]))
    if names[:1] == ['<module>']:                       # an error of this script
        print('this script:', errors[-1], flush=True)


sys.excepthook = caught


def blocks(name, *lists):
    sides = [side for _name, own in lists for side in own]
    assert len(set(sides)) == len(sides)
    write_exodus(work / name, (CORNERS - .5) * [.4, 1., .2],
                 [(n, 'SHELL4', np.array([SIDES[k] for k in own])) for n, (_name, own) in enumerate(lists, 1)],
                 [each for each, _own in lists])
    return work / name


rocket = blocks('rocket.exo', ('hull', (0, 2)), ('nose', (4,)), ('tail', (1, 3, 5)))
same = blocks('same blocks.exo', ('hull', (0, 2, 3)), ('nose', (4,)), ('tail', (1, 5)))
others = blocks('other blocks.exo', ('hull', (0, 2, 3)), ('front', (4,)), ('back', (1, 5)))
write_stl(work / 'whole.stl', box([.4, 1., .2]) - np.array([.2, .5, .1]))
(work / 'damaged.stl').write_text('solid nothing\nfacet\n')
(work / 'ram.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,100,0\n12e9,100,0\n')
window = open_window(1500, 950)
window.main_tabs.setCurrentIndex([window.main_tabs.tabText(n) for n in range(window.main_tabs.count())].index('PO Solver'))
settle(window, .5)
page = window.po_solver.workspace


def shown():
    """The blocks in the 3-D view."""
    return sorted(str(group).split('/', 1)[-1] for group in page.canvas.model.group_ids
                  if page.canvas.model.group(group).visible) if hasattr(page.canvas, 'model') else None


def recent(name):
    """Pick this mesh from the list of the last ones."""
    choice = page.mesh.choice
    at = next(n for n in range(choice.count()) if choice.itemText(n).startswith(name))
    choice.setCurrentIndex(at)
    choice.activated.emit(at)


def gone():
    browse(page, work / 'moved away.exo')
    browse(page, rocket)
    (work / 'moved away.exo').unlink()


WAYS = {
    'another mesh with the same blocks': (None, lambda: browse(page, same, False)),
    'a mesh with other blocks': (None, lambda: browse(page, others, False)),
    'a mesh without blocks': (None, lambda: browse(page, work / 'whole.stl', False)),
    'a damaged file': (None, lambda: browse(page, work / 'damaged.stl', False)),
    'a file that is no mesh': (None, lambda: browse(page, work / 'ram.csv', False)),
    'a mesh dropped on the tab': (None, lambda: drop(page.canvas, others)),
    'one of the last meshes that is no longer there': (gone, lambda: recent('moved away.exo')),
    'the same mesh again': (None, lambda: browse(page, rocket, False)),
    'other units': (None, lambda: page.units.setCurrentIndex((page.units.currentIndex() + 1) % page.units.count())),
}
for way, (before, change) in WAYS.items():
    for hidden in ((), ('hull',), ('hull', 'nose'), ('nose', 'tail'), ('hull', 'nose', 'tail')):
        shutil.copy(rocket, work / 'moved away.exo')
        browse(page, rocket)
        if before:
            before()
        page.materials.show_all()
        for each in hidden:
            page.materials._eyes[each].click()
        settle(window, .05)
        assert page.materials.hidden() == set(hidden), page.materials.hidden()
        errors.clear()
        change()
        pause(20, lambda: not page._look.isActive() and not page._reading())
        settle(window, .05)
        kept = way in ('the same mesh again', 'other units')
        lines = [name for name, _material in page.materials.lines().values()]
        right = not errors and page.materials.hidden() == (set(hidden) if kept else set())
        wrong += not right
        print(f"{'right' if right else 'WRONG'} {', '.join(hidden) or 'nothing'} hidden, then {way}: lines {lines}, hidden {sorted(page.materials.hidden())}, "
              f"{page.mesh_size.text()!r} {page.mesh_hint.text()!r} {errors[:1]}", flush=True)
print(f'=== {wrong} WRONG')
faulthandler.cancel_dump_traceback_later()
os._exit(bool(wrong))
