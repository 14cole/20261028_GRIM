"""A click on "Solve the round body with GHOST" in the moment when another mesh has just been read.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-122/ghost_checkbox.py [typed]

The mesh before has blocks, one part of the skin is coated from a mesh of its own, and the next mesh has no blocks. The tab looks every 150 ms whether the
mesh has been read. A click in between reaches _with_ghost, which draws the shape with the list of materials of the mesh before.
With a typed name for the result this is KeyError: 'rest'. While the name is the proposed one, the click changes it, and that brings the list up to date.
"""
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import numpy as np
from PySide6.QtTest import QTest
from probe_kit import leave
from window import open_window, settle, work
from tests import test_assembly_features as shared, test_assembly_surface_files as exodus
from tests.test_assembly_mesh import write_stl

errors = []


def caught(kind, value, trace):
    errors.append((kind.__name__, str(value), traceback.extract_tb(trace)[-1].name))
    if trace.tb_frame.f_globals.get('__name__') == '__main__' and trace.tb_next is None or 'window' not in globals():
        traceback.print_exception(kind, value, trace)


sys.excepthook = caught
body = shared.box((.4, 1., .2))
for name, triangles in (('box.stl', body), ('front.stl', body[np.isclose(body[..., 1].min(axis=1), .5)]), ('open.stl', body[2:])):
    write_stl(work / name, triangles)
sides = [(1, 'SHELL4', np.array([list(exodus.QUADS[side]) for side in (0, 2, 4, 1)])), (2, 'SHELL4', np.array([[4, 5, 6, 7], list(exodus.QUADS[3])]))]
exodus.write_exodus(work / 'blocks.exo', (exodus.CORNERS - .5) * [.4, 1., .2], sides, ['hull', 'nose'])

window = open_window(1400, 860); settle(window, .2)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .3)
page = window.po_solver.workspace
from po_method import with_boxes
with_boxes(page)             # the "Method" list, since UPD-283


def choose(name):
    page.mesh.set_path(str(work / name)) if hasattr(page.mesh, 'set_path') else page.mesh.edit.setText(str(work / name))
    page.mesh.editing_finished.emit()


def until_read(events):
    end = time.monotonic() + 15
    while time.monotonic() < end and (page._survey is None or page._survey.blocks is None):
        settle(window, .05) if events else time.sleep(.01)
    return page._survey is not None and page._survey.blocks is not None


try:
    print('mesh with blocks read:', until_read(choose('blocks.exo') or True)); settle(window, .3)
    print('lines:', list(page.materials.lines()))
    page.set_area(str(work / 'front.stl')); settle(window, .3)
    if 'typed' in sys.argv:             # else the click also changes the proposed name, and that looks at the mesh first
        page.output.edit.selectAll(); QTest.keyClicks(page.output.edit, 'my result'); settle(window, .1)
    for name in ('open.stl', 'box.stl'):
        choose('blocks.exo'); until_read(True); settle(window, .4)
        choose(name)
        print(name, 'read, and the tab has not looked yet:', until_read(False), '| lines still', list(page.materials.lines()))
        errors.clear(); print('   coated part', Path(page.area).name, '| blocks', page._has_blocks(), '| colors of', list(page.materials.colors())); before = page.round_body.isChecked(); page.round_body.click()
        print('   the click:', errors or 'right', '| checkbox', before, '->', page.round_body.isChecked())
        settle(window, .4); print('   0.4 s later: lines', list(page.materials.lines()), '| drawn', page._drawn is not None and page._drawn[0] is page._survey)
except Exception:
    traceback.print_exc()
leave(0)
