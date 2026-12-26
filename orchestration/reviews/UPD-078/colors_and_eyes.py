"""UPD-078: the colors and the eyes of the PO Solver tab, against a small model of what a person expects.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-078/colors_and_eyes.py [lot,solve,broken,names] [SECONDS [SEED]]

lot:    materials, colors, eyes, names, rays, units, themes, the mesh exported again, another mesh and a new start of GRIM, drawn by lot. After each step:
        one material has one color; it keeps it while it is in use, unless a person picks another; no two share one while there are enough; the squares,
        the parts and every triangle of the view have these colors; exactly the blocks that are not hidden are drawn; what is solved doesn't change.
solve:  blocks hidden and colors picked, then solved: the file is what the solver gives without the tab.
broken: colors kept for the next start that nobody can read.
names:  long names over the plot in every width, in both themes.
"""
import json
import os
import random
import sys
import time
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-073'), str(HERE.parent / 'UPD-063'), str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtCore import QEvent, QSettings
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication, QColorDialog, QMessageBox
from hand import browse, coat, coat_part, looks, open_results, pause, read, set_box
from window import app, open_window, settle, work
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.integrations.ghost import load_ghost_module
from GRIM_Backend.po.entries import COLORS, METAL_COLOR
from GRIM_Backend.ui.palette import APPLICATION_PALETTES
from tests.test_assembly_features import box, write_stl
from tests.test_assembly_surface_files import CORNERS, QUADS, write_exodus

parts = sys.argv[1].split(',') if len(sys.argv) > 1 else ['lot', 'solve', 'broken', 'names']
seconds, seed = float(sys.argv[2]) if len(sys.argv) > 2 else 50., int(sys.argv[3]) if len(sys.argv) > 3 else 1
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
rng, wrong, window = random.Random(seed), 0, None
SIDES = [*QUADS, [4, 5, 6, 7]]


def say(right, text):
    global wrong
    wrong += not right
    if not right and wrong > 15:
        return
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def blocks(name, *lists):
    write_exodus(work / name, (CORNERS - .5) * [.4, 1., .2], [(n, 'SHELL4', np.array([SIDES[k] for k in sides])) for n, (_name, sides) in enumerate(lists, 1)], [each for each, _sides in lists])


def start(fresh=False):
    global window
    if window is not None:
        window.po_solver.request_cancel(); pause(20, lambda: not window.po_solver.job_is_running()); window.close(); window.deleteLater(); pause(.1)
    if fresh:
        (work / 'grim.ini').unlink(missing_ok=True)
    window = open_window(1500, 860); settle(window, .1)
    window.main_tabs.setCurrentWidget(window.po_solver); settle(window, .1)
    return window.po_solver.workspace


six = [(name, [k]) for k, name in enumerate(('hull', 'nose', 'fin', 'tail', 'left wing', 'right wing'))]
blocks('six.exo', *six); blocks('two.exo', ('hull', [0, 1, 2]), ('nose', [3, 4, 5])); blocks('one.exo', ('all', range(6)))
write_stl(work / 'box.stl', box((1., 3., .5))); write_stl(work / 'front.stl', box((1., 3., .5))[np.isclose(box((1., 3., .5))[..., 1].min(axis=1), 1.5)])
rams = [work / f'ram {letter}.csv' for letter in 'abcdefghij']
for number, ram in enumerate(rams):
    ram.write_text(f'frequency_hz,resistance_ohm,reactance_ohm\n1e9,{100 + 20 * number},140\n9e9,140,160\n')


def solved_as(page):
    """The settings that Solve would use, or why it refuses."""
    try:
        return page.settings()
    except ValueError as refused:
        return str(refused)


def square(page, key):
    image = page.materials._squares[key].icon().pixmap(16, 16).toImage()
    return image.pixelColor(image.rect().center()).name()


def view(page):
    """What the view shows: {part: color} of its parts, and for each drawn triangle its color with its corners."""
    model = page.canvas.model
    shown = {name: model.group(name).style['color'] for name in model.group_ids if name.startswith('block/') or name in ('coated area', 'bare metal')}
    if 'body' not in model.group_ids:
        return shown, []
    body = model.group('body')
    rgb = np.round(np.asarray(body.style['color'])[:, :3] * 255).astype(int)
    return shown, [('#%02x%02x%02x' % tuple(c), tuple(np.round(t, 6).ravel())) for c, t in zip(rgb, np.asarray(body.master_geometry))]


if 'lot' in parts:
    page, picked, hidden, mesh, counts = start(True), {}, set(), 'six.exo', {}
    browse(page, work / mesh); looks(page, '3', '0:90:30', '0')
    before, end = {}, time.monotonic() + seconds

    def step():
        """One thing that a person does; returns its name, and whether colors may change by it."""
        global page, mesh, hidden
        lines = list(page.materials.lines())
        what = rng.choices(['material', 'metal', 'pick', 'cancel', 'eye', 'name', 'rays', 'units', 'theme', 'export', 'mesh', 'start', 'part', 'click'], [30, 9, 14, 3, 22, 5, 5, 3, 5, 5, 6, 2, 6, 4])[0]
        key = rng.choice(lines)
        file = page.materials.materials()[key]
        if what == 'material':
            coat(page, rng.choice(rams), lines.index(key))
        elif what == 'metal':
            coat(page, '', lines.index(key))
        elif what in ('pick', 'cancel'):
            color = QColor(rng.choice([*COLORS, '#ffffff', '#123456', METAL_COLOR])) if what == 'pick' else QColor()
            has = page.materials.colors()[key]          # a line can have appeared since the last look, with a mesh that took long
            with mock.patch.object(QColorDialog, 'getColor', return_value=color) as asked:
                page.materials._squares[key].click()
            if asked.call_args[0][0].name() != has:
                say(False, f'the color window opens with {asked.call_args[0][0].name()} for {key!r}, which has {has}')
            if what == 'pick':
                picked[file or ''] = color.name()
        elif what == 'eye' and len(lines) > 1:
            page.materials._eyes[key].click(); hidden ^= {key}
        elif what == 'name':
            page.materials._names[key].click()
        elif what == 'rays':
            page.bounce_row.wanted.setChecked(not page.bounce_row.wanted.isChecked())
        elif what == 'units':
            page.units.setCurrentIndex(rng.randrange(page.units.count()))
        elif what == 'theme':
            window._apply_application_palette(rng.choice(list(APPLICATION_PALETTES))) if hasattr(window, '_apply_application_palette') else page.apply_application_palette(APPLICATION_PALETTES[rng.choice(list(APPLICATION_PALETTES))])
        elif what == 'export':
            stamp = time.time_ns(); os.utime(work / mesh, ns=(stamp, stamp)); QApplication.sendEvent(page, QEvent(QEvent.Type.WindowActivate))
        elif what == 'mesh':
            new = rng.choice(['six.exo', 'two.exo', 'one.exo', 'box.stl'])
            hidden = hidden if new == mesh else set()
            mesh = new; browse(page, work / mesh, wait=False)
        elif what == 'part' and mesh == 'box.stl':
            coat_part(page, work / 'front.stl') if not page.area else page.whole_button.click(); hidden = set()
        elif what == 'click':
            page.canvas.clicked.emit(rng.uniform(100, 700), rng.uniform(100, 500), False)
        elif what == 'start':
            # A coating that a block has by its name from an earlier mesh, and that nobody confirmed, isn't kept: so before UPD-078 too (forgotten.py).
            kept, confirmed = (page.materials.colors(), page.materials.materials()), page._agreed == page._coated_lines()
            page = start(); hidden = set(); read(page)
            if confirmed and (page.materials.colors(), page.materials.materials()) != kept:
                say(False, f'after a new start {page.materials.colors()}, {page.materials.materials()}, not {kept}')
        return what

    while time.monotonic() < end:
        used, coats = before, page.materials.materials()
        solved = solved_as(page) if page.materials.lines() else None
        what = step(); counts[what] = counts.get(what, 0) + 1
        if rng.random() < .7:
            read(page)
            if page.bounce_row.wanted.isChecked():
                pause(3, lambda: any(each.startswith('rays/') for each in page.canvas.model.group_ids))
        else:
            pause(rng.choice([0, .02, .1])); read(page)
        materials, colors, lines = page.materials.materials(), page.materials.colors(), list(page.materials.lines())
        # Blocks go before a part that was chosen for another mesh. A part that doesn't lie on the skin isn't drawn: the body has the color of the rest then.
        chosen = bool(page.area) and '' in lines
        area = chosen and page._area_survey is not None and len(page._area_survey.shown) > 0
        about = f'after "{what}" (step {sum(counts.values())}, {mesh}{", part" if area else ""})'
        if what in ('pick', 'cancel', 'eye', 'name', 'rays', 'theme', 'click') and solved_as(page) != solved:
            say(False, f'{about}: other settings are solved')
        by_file = {}
        for key, file in materials.items():
            by_file.setdefault(file or '', set()).add(colors[key])
        if any(len(each) > 1 for each in by_file.values()):
            say(False, f'{about}: one material has several colors: {by_file}')
        for file, own in by_file.items():
            if file in picked and own != {picked[file]}:
                say(False, f'{about}: {Path(file).name or "metal"} was picked {picked[file]} and has {own}')
        given = [next(iter(own)) for file, own in by_file.items() if file and file not in picked]
        if len(set(given)) < len(given) and len(given) + len(picked) <= len(COLORS):
            say(False, f'{about}: two materials share a color without need: {by_file}')
        old = {file or '': used[key] for key, file in coats.items() if key in used}
        for file, own in by_file.items():
            if file in old and file not in picked and own != {old[file]}:
                say(False, f'{about}: {Path(file).name or "metal"} went from {old[file]} to {own}')
        if {key: square(page, key) for key in lines} != colors:
            say(False, f'{about}: the squares show something else')
        hidden = hidden if len(lines) > 1 else set()
        if set(page.materials.hidden()) != hidden:
            say(False, f'{about}: hidden are {set(page.materials.hidden())}, not {hidden}'); hidden = set(page.materials.hidden())
        shown, triangles = view(page)
        rays, has_blocks = page.bounce_row.wanted.isChecked(), len(lines) > 1 and not chosen
        name_of = (lambda key: f'block/{key}') if has_blocks else (lambda key: 'coated area' if key == '' and area else 'bare metal' if area else None)
        expected = {name_of(key): METAL_COLOR if rays else colors[key] for key in lines if name_of(key)} if has_blocks or area else None
        if chosen and not area:
            expected = dict.fromkeys(shown, METAL_COLOR if rays else colors[next(key for key in lines if key)])
        if expected is not None and shown != expected:
            say(False, f'{about}: the parts of the view have {shown}, not {expected}')
        model = page.canvas.model
        wanted = [(shown[name], tuple(np.round(t, 6).ravel())) for name in shown if name not in {name_of(key) for key in hidden} for t in np.asarray(model.group(name).master_geometry)]
        if sorted(wanted) != sorted(triangles):
            say(False, f'{about}: {len(triangles)} triangles are drawn, {len(wanted)} expected, colors {set(c for c, _t in triangles)} and {set(c for c, _t in wanted)}')
        for key in lines if len(lines) > 1 else ():
            if page.materials._eyes[key].accessibleName().split()[0] != ('Show' if key in hidden else 'Hide') or not page.materials._eyes[key].isVisible():
                say(False, f'{about}: the eye of {key} says {page.materials._eyes[key].accessibleName()}')
        before = colors
    print(f'      {sum(counts.values())} steps: ' + ', '.join(f'{k} {v}' for k, v in sorted(counts.items())))
    say(not wrong, 'lot: colors, squares, view and eyes as a person expects')

if 'solve' in parts:
    solver = load_ghost_module('ghost_backend.assembly.mesh_estimate').estimate_body_from_mesh
    page = start(True); browse(page, work / 'six.exo'); page.units.setCurrentIndex(page.units.findData('meters')); looks(page, '3', '0:350:10', '0, 20'); read(page)
    coat(page, rams[0], 1); coat(page, rams[4], 3)
    for key in ('nose', 'hull', 'fin'):
        page.materials._eyes[key].click()
    with mock.patch.object(QColorDialog, 'getColor', return_value=QColor('#ffffff')):
        page.materials._squares['nose'].click()
    page.solve_button.click(); pause(60, lambda: not page.job_is_running())
    keys = {name: None for name, _side in six} | {'nose': str(rams[0]), 'tail': str(rams[4])}
    solver(mesh=str(work / 'six.exo'), units='meters', frequencies_ghz=(3.,), azimuths_deg=tuple(np.arange(0., 351., 10.)), elevations_deg=(0., 20.), coating='', coated_area='', block_coatings=keys, bounces=None, flip_normals=False,
           output_grim=str(work / 'direct.grim'))
    own, direct = RcsGrid.load(page.result), RcsGrid.load(str(work / 'direct.grim'))
    say(np.allclose(own.rcs, direct.rcs, rtol=1e-12, atol=0), f'solve: three of six blocks hidden, {own.rcs.size} samples as the solver gives them without the tab')
    say(page.materials.hidden() == {'nose', 'hull', 'fin'}, 'solve: they stay hidden after the run')

if 'broken' in parts:
    kept_folder = work / 'results'; kept_folder.mkdir(exist_ok=True)
    page = start(True); browse(page, work / 'six.exo'); looks(page, '5', '0:80:20', '0'); coat(page, rams[1], 2); page.output.set_folder(str(kept_folder)); read(page)
    window.close(); window = None; pause(.1)
    settings = QSettings(str(work / 'grim.ini'), QSettings.IniFormat)
    name = next(key for key in settings.allKeys() if key.startswith('po-solver'))
    good = json.loads(settings.value(name))
    say(set(good['paint']) == {'given', 'picked'}, f'broken: kept are {good["paint"]}')
    for paint in (None, [], 'x', 3, {}, {'given': None, 'picked': {}}, {'given': {}, 'picked': []}, {'given': {str(rams[1]): 7}, 'picked': {str(rams[1]): 'no color', '': None}}, {'given': {str(rams[1]): '#010203'}, 'picked': {}}, 'missing'):
        last = dict(good, paint=paint)
        if paint == 'missing':
            del last['paint']
        settings.setValue(name, json.dumps(last)); settings.sync()
        page = start(); read(page)
        colors = page.materials.colors()
        fine = Path(page.mesh.path() or 'none').name == 'six.exo' and page.materials.materials()['fin'] == str(rams[1]) and all(QColor(color).isValid() for color in colors.values())
        say(fine and page.axes['frequencies_ghz'].list.text() == '5', f'broken: with {json.dumps(paint)[:80].replace(str(work), "...")} the entries come back, colors {colors["hull"]} and {colors["fin"]}' + ('' if page.output.chosen_folder() == str(kept_folder) else ', the folder does not'))
        window.close(); window = None; pause(.1)         # it writes its own entries, so before the next ones

if 'names' in parts:
    page = start(True); browse(page, work / 'box.stl'); looks(page, '3', '0:350:10', '0'); read(page); page.solve_button.click(); pause(60, lambda: not page.job_is_running())
    first = Path(page.result)
    for text in ('W' * 34, 'i' * 60, 'leading_edge_of_the_left_wing_po', 'ÄÖÜ µ 90°'):
        (work / f'{text}.grim').write_bytes(first.read_bytes()); open_results(page, work / f'{text}.grim')
    out, seen = [], set()
    for theme in list(APPLICATION_PALETTES)[:3]:
        page.apply_application_palette(APPLICATION_PALETTES[theme])
        for width in range(960, 2300, 45):
            window.resize(width, 760); pause(.03); page.plot.canvas.draw()
            figure = page.plot.figure
            seen.add(len(figure.legends))
            for legend in figure.legends:
                box_ = legend.get_window_extent()
                if box_.x1 > figure.bbox.width + .5 or box_.x0 < -.5 or box_.y1 > figure.bbox.height + .5:
                    out.append((theme, width, round(box_.x1 - figure.bbox.width)))
    say(not out, f'names: no name runs out of the plot {out[:3]}')
    say(1 in seen, 'names: they are over the plot where there is room')

if window is not None:
    window.close()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush(); os._exit(bool(wrong))
