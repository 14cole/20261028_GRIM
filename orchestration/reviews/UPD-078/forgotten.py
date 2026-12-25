"""A coating that a block shows because an earlier mesh had a block of that name: is it still there at the next start of GRIM? (Older than UPD-078.)

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-078/forgotten.py
"""
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from hand import browse, coat, looks, pause, read
from window import app, open_window, settle, work
from tests.test_assembly_surface_files import CORNERS, QUADS, write_exodus
SIDES = [*QUADS, [4, 5, 6, 7]]
def blocks(name, *lists):
    write_exodus(work / name, (CORNERS - .5) * [.4, 1., .2], [(n, 'SHELL4', np.array([SIDES[k] for k in sides])) for n, (_name, sides) in enumerate(lists, 1)], [each for each, _sides in lists])
blocks('two.exo', ('hull', [0, 1, 2]), ('nose', [3, 4, 5])); blocks('one.exo', ('all', range(6)))
(work / 'ram.csv').write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,100,140\n9e9,140,160\n')
window = None
def start():
    global window
    if window is not None:
        window.close(); pause(.2)
    window = open_window(1500, 860); settle(window, .1); window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .1)
    return window.po_solver.workspace
show = lambda page: {k: v[1] for k, v in page.materials.lines().items()}
page = start(); browse(page, work / 'two.exo'); looks(page, '3', '0:90:30', '0'); coat(page, work / 'ram.csv', 1); print('two.exo, nose coated:', show(page), 'agreed', {k: Path(v).name for k, v in page._agreed.items()})
browse(page, work / 'one.exo'); print('another mesh:', show(page))
coat(page, work / 'ram.csv', 0); coat(page, '', 0); print('its only block coated, then metal:', show(page))
browse(page, work / 'two.exo'); print('two.exo again:', show(page), 'agreed', page._agreed)
before = show(page)
page = start(); read(page); print('after a new start:', show(page), 'agreed', page._agreed)
page.solve_button.click(); pause(20, lambda: not page.job_is_running()); print('Solve says:', page.error.text() if page.error.isVisible() else 'nothing, it solves')
print('ALL RIGHT' if show(page) == before else 'WRONG: the list showed another material when GRIM was closed')
sys.stdout.flush(); os._exit(show(page) != before)
