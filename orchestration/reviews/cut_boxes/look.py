"""Are the texts in the boxes above the PO Solver tab's plot whole?

    ../UPD-024_to_028/run.sh CHECKOUT ../cut_boxes/look.py [tried]

A saved run is opened in a new GRIM without a solve before, as on the owner's PC, then a second one with longer numbers. Every box is measured: the room for
its text against what the text needs. With `tried`, the boxes follow their contents (`AdjustToContents`). The last lines say how small the window can be
made with these runs, because boxes with longer texts take more room.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtWidgets import QComboBox, QStyle, QStyleOptionComboBox
from window import app, open_window, settle, work
from GRIM_Backend.integrations.ghost import load_ghost_module
from tests.test_assembly_features import box, write_stl

wrong = 0
write_stl(work / 'box.stl', box((1., 3., .5)))
solver = load_ghost_module('ghost_backend.assembly.mesh_estimate').estimate_body_from_mesh
import inspect
names = inspect.signature(solver).parameters
runs = {'short numbers': dict(frequencies_ghz=(.1, .2), azimuths_deg=np.arange(0., 91., 10.), elevations_deg=(0., 5.)),
        'long numbers': dict(frequencies_ghz=(.10125, .15375, .20625), azimuths_deg=np.arange(-12.5, 91., 10.), elevations_deg=(-2.375, 0., 12.625))}
for name, looks in runs.items():
    solver(mesh=str(work / 'box.stl'), units='meters', output_grim=str(work / f'{name}.grim'), coating='', coated_area='', block_coatings={}, bounces=None, flip_normals=False,
           **looks) if 'mesh' in names else print('the solver asks for', list(names))


def look(plot, label):
    global wrong
    for choice in [plot.along, *(each for _label, each in plot.at.values()), plot.polarization]:
        if not choice.isVisible():
            continue
        for row in range(choice.count()):
            option = QStyleOptionComboBox(); choice.initStyleOption(option)
            room = choice.style().subControlRect(QStyle.ComplexControl.CC_ComboBox, option, QStyle.SubControl.SC_ComboBoxEditField, choice).width()
            need = choice.fontMetrics().horizontalAdvance(choice.itemText(row))
            if row and need <= room:
                continue
            wrong += need > room
            print(f'{"right" if need <= room else "WRONG"} {label}: {choice.accessibleName()}, "{choice.itemText(row)}" needs {need} px and has {room}', flush=True)


window = open_window(1550, 900)
window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .2)
page = window.po_solver.workspace
plot = page.plot
if 'tried' in sys.argv:
    for choice in [plot.along, *(each for _label, each in plot.at.values()), plot.polarization]:
        choice.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
for name in runs:
    page.open_result(str(work / f'{name}.grim')); settle(window, .5)
    look(plot, name)
    smallest = window.minimumSizeHint().expandedTo(window.minimumSize())
    window.resize(400, 300); settle(window, .3)
    print(f'     {name}: the window can be made {window.width()} x {window.height()} (its least size is {smallest.width()} x {smallest.height()}), the row above the plot needs {plot.layout().itemAt(0).minimumSize().width()} px and has {plot.width()}')
    look(plot, f'{name}, least window')
    for width in (1044, 1100, 1200, 1300):
        window.resize(width, 650); settle(window, .3)
        look(plot, f'{name}, window {window.width()} px wide')
    window.grab().save(str(Path(os.environ.get('PICTURES', work)) / f'boxes {name}{" tried" if "tried" in sys.argv else ""} small.png'))
    window.resize(1550, 900); settle(window, .3)
    window.grab().save(str(Path(os.environ.get('PICTURES', work)) / f'boxes {name}{" tried" if "tried" in sys.argv else ""}.png'))
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush(); os._exit(bool(wrong))
