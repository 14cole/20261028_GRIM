"""UPD-155: round parts that GHOST solved lying on their side, stood up at the points of a CSV, against exact fields.

    PYTHONPATH=orchestration/checks python stand_up.py CHECKOUT OUT [PART...]

The part is a few small scatterers on one axis, each of them round about it. Its field is known exactly for every look, so that GHOST's
file of it (axis level, toward azimuth 0) and the vehicle with a copy at each point, axis out of the skin, can both be written down.
Everything goes through the Assembly tab.

sweeps     every sweep of GHOST that holds the angles from 0 to 90 deg off the axis, and some that don't
coarse     sweeps with wide steps: what GRIM says
solver     GHOST's own page solves two spheres on the axis: the exact series, moved up the axis, says what must come out
moved      the phase center was moved with Phase Center, along the axis and off it
names      histories and file names with "placed" in them
pair       two whole round bodies, with the part and without it, given to the window with a CSV
page       the box on the page: back and forth, after a build, saved and opened, another file
script     the same by script, and what a script is not told
looks      whether the words fit, in four themes and a narrow window (PICTURES: a folder for them)
everywhere the part counts from every direction in its file, not only from outside the skin
upright    a run script had the axis up in the first place
after      files that Plotting changed before
slanted    outward directions that point anywhere
advice     what GRIM advises when looks are missing, followed to the letter
dropped    the files dropped on the tab
commands   the saved vehicle built by command line
keep       with an older GRIM: vehicles saved and built in the folder KEPT; then with the new one: opened
random=N   any order of clicks, SEED
"""
import sys
import time
from pathlib import Path

HERE_155 = Path(__file__).resolve().parent
mine_155 = sys.argv[3:]
del sys.argv[3:]
source_155 = (HERE_155.parent / 'UPD-123' / 'copies.py').read_text(encoding='utf-8')
__file__ = str(HERE_155.parent / 'UPD-123' / 'copies.py')
exec(compile(source_155[:source_155.index('began = time.time()')], __file__, 'exec'))
import json
import os
import shutil

from ghost_backend.assembly import fields as ghost_fields
from GRIM_Backend.assembly.gaps import response_traits
from GRIM_Backend.assembly.part_dialogs import SolidDialog

wrong = 0
#           height on the axis in meters, along the axis, across it
ROUND_PART = [(.004, .8, .3), (.012, -.2 + .1j, .5j), (.02, .4j, -.25)]
SMALL = .01


def say(right_, text):
    global wrong
    wrong += not right_
    print('right' if right_ else 'WRONG', text, flush=True)


def as_wires(part):
    """The same part for truth(): what is round about z is one share along it and one each along x and y."""
    return [((0., 0., h), axis, SMALL * share) for h, a, b in part for axis, share in (((0., 0., 1.), a), ((1., 0., 0.), b), ((0., 1., 0.), b))]


def native(angle, ghz, part=ROUND_PART):
    """The part as GHOST's round-body solver sees it: VV in the plane of the axis and HH across it, by the angle from the axis."""
    c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
    phase = [SMALL * np.exp(2j * wavenumber(ghz) * h * c) for h, _, _ in part]
    return (sum((a * s ** 2 + b * c ** 2) * f for (_, a, b), f in zip(part, phase)), sum(b * f for (_, _, b), f in zip(part, phase)))


DISC = [(0., -.01), (.03, -.01), (.03, 0.), (0., 0.)]           # radius and height in meters
WITH_BOLT = [*DISC[:3], (.006, 0.), (.006, .004), (0., .004)]


def ghost(name, az, el, part=ROUND_PART, history='solver=bor_mom_rcs', spoil=None, axis_el=0., ghz=GHZ, outline=((0., .02), (.01, .01), (0., 0.))):
    """The file that GHOST's page writes for the part."""
    angles = ghost_fields.radar_grid_aspects(az, el, 0., axis_el)
    bodies = {}
    for f in ghz:
        vv, hh = native(angles, f, part)
        bodies[float(f)] = dict(theta_deg=angles, amp_vv=vv + 0j, amp_hh=hh + 0j)
    ghost_fields.save_monostatic_grim(bodies, np.array(outline, float), str(p.work / name), azimuths_deg=az, elevations_deg=el,
                                      axis_az_deg=0., axis_el_deg=axis_el, roll_deg=0., history=history)
    if spoil:
        grid = RcsGrid.load(p.work / name)
        spoil(grid.rcs)
        grid.save(p.work / name)
    return name


def difference(name, *files):
    """With the part less without it, subtracted as in Plotting."""
    whole, less = (RcsGrid.load(p.work / file) for file in files)
    whole.coherent_subtract(less).save(p.work / name)
    return name


def lying(name, az, el, part=ROUND_PART, **more):
    """GHOST's files with the part and without it, subtracted: only then it is a part and not a whole body."""
    nothing = [(0., 0., 1e-9)]
    return difference(name, ghost(f'with_{name}', az, el, part, **more), ghost(f'less_{name}', az, el, nothing))


def add_solid(response, places, stand=None, name='Bolt', columns='x,y,z', without=None, mirror=None):
    """+ Add part, 3-D part. Returns what the window showed: whether the row was there, its words, and what it said at the end."""
    (p.work / f'{name}.csv').write_text('\n'.join([columns, *(row if isinstance(row, str) else ','.join(repr(float(v)) for v in np.divide(row, INCH))
                                                            for row in places)]) + '\n')
    seen_ = {}

    def answer(dialog):
        for picker, file in ((dialog.pickers['response'], response), (dialog.csv, f'{name}.csv'), (dialog.pickers['without_gap'], without)):
            if file:
                picker.set_path(str(p.work / file)); picker.editing_finished.emit()
        dialog.name_edit.setText(name)
        choice = dialog.stand_up
        seen_.update(row=dialog.form.isRowVisible(choice), said=choice.said.text(), checked=choice.box.isChecked(),
                     without=dialog.form.isRowVisible(dialog.pickers['without_gap']))
        if stand and seen_['row']:
            choice.box.click()
        if mirror:
            dialog.mirror.box.setChecked(True); dialog.mirror.axes[mirror].click()
        dialog.accept()
        seen_['problem'] = dialog.problem.text() if dialog.problem.isVisibleTo(dialog) else ''
        if seen_['problem']:
            dialog.reject()
        return dialog.result()

    p.on_dialog['SolidDialog'] = answer
    panel.add_part_actions['piece'].trigger()
    settle()
    return seen_


WIRES[:] = as_wires(ROUND_PART)
body_file('body.grim')
write_stl('body.stl', deck_body())
write_stl('tube.stl', tube_body())
BODY = field('body.grim')
SKIN_155 = [((.05, -.1, .1), UP), ((-.1, -.3, .1), UP), ((.1, .35, .4), UP), ((.1, -.2, -.1), (0, 0, -1)), ((-.2, -.3, .02), (-1, 0, 0)), ((.2, .3, .3), (1, 0, 0))]
SPOTS_155 = [place for place, _ in SKIN_155]
WANTED = truth([(at, normal, turned(normal)) for at, normal in SKIN_155], behind_block)


def sweeps_():
    level, full = np.arange(0., 91.), np.arange(0., 360., 1.)
    for name, az, el, holds in (
            ('0 to 90', level, [0.], True), ('0 to 90 by a half', np.arange(0., 90.1, .5), [0.], True), ('-90 to 90', np.arange(-90., 91.), [0.], True),
            ('0 to 180', np.arange(0., 181.), [0.], True), ('-180 to 180', np.arange(-180., 181.), [0.], True), ('1 to 360', np.arange(1., 361.), [0.], True),
            ('270 to 450', np.arange(270., 451.), [0.], True), ('0 to 90 by 7.5', np.arange(0., 90.1, 7.5), [0.], None), ('0 to 359', full, [0.], True), ('up', [0.], level, True), ('down and up', [0.], np.arange(-90., 91.), True),
            ('all around at three elevations', full, [0., 30., 60.], True), ('90 to 270', np.arange(90., 271.), [0.], False), ('0 to 89', np.arange(0., 90.), [0.], False),
            ('1 to 90', np.arange(1., 91.), [0.], False), ('0 to 90 at elevation 10', level, [10.], False), ('a sphere of looks', np.arange(0., 360., 2.), np.arange(-90., 91., 2.), True)):
        file = lying(f"{name.replace(' ', '_')}.grim", az, el)
        start_vehicle()
        seen_ = add_solid(file, SPOTS_155, stand=True)
        built = None
        if not seen_['problem']:
            panel.shadow.setChecked(True); settle()
            if panel.build_button.isEnabled():
                built = build(f"built_{file}") - BODY
        off = None if built is None else np.abs(built - WANTED).max() / np.abs(WANTED).max()
        if holds is None:
            print('       no verdict:', name, off, seen_['problem'], [line for line in advice().splitlines() if 'step' in line.lower()])
            continue
        say(seen_['row'] and not seen_['checked'] and (off is not None and off < 2e-3 if holds else built is None and bool(seen_['problem'])),
            f"azimuths and elevations {name}: {'off by %.1e of the peak' % off if off is not None else seen_['problem'] or panel.next_step_label.text()}")


def coarse_():
    """Sweeps with wide steps: GRIM says so before the field is noticeably off."""
    for step in (5., 7.5, 10., 15., 30., 45.):
        file = lying(f'every_{step:g}.grim', np.arange(0., 90.1, step), [0.])
        start_vehicle()
        add_solid(file, SPOTS_155, stand=True)
        panel.shadow.setChecked(True); settle()
        off = np.abs(build(f'built_{file}') - BODY - WANTED).max() / np.abs(WANTED).max()
        told_ = [line for line in advice().splitlines() if 'stored angles are too far apart' in line]
        say(off < .05 or bool(told_), f'every {step:g} deg: {off:.1e} of the peak off | {told_}')


def solver_():
    """GHOST's own page, in its tab."""
    probe = (HERE_155.parents[1] / 'checks' / 'probes' / 'probe_bor.py').read_text(encoding='utf-8')
    space_ = dict(np=np, special=__import__('scipy.special').special, C0=C0, BACKEND=p.tree / 'tools/GHOST/ghost_backend', p=p)
    exec(compile(probe[probe.index('def sphere('):probe.index('def solve(path')], 'probe_bor.py', 'exec'), space_)
    tabs.setCurrentIndex(next(i for i in range(tabs.count()) if 'GHOST' in tabs.tabText(i))); p.pump()
    from ghost_backend.ui.solver import SolverTab
    page = window.findChildren(SolverTab)[0] if window.findChildren(SolverTab) else None
    print('      page', page)
    files_ = {}
    for name, radius, along in (('with', .02, .05), ('without', .012, .02)):
        path = space_['write_geo'](name, [('skin', '2 0 0 0 0', space_['profile'](radius, along))])
        if hasattr(page, 'edit_geo_path'):
            page.edit_geo_path.setText(str(path))
        else:                               # since UPD-166 both pages have one geometry
            window.ghost_integration.workspace.geometry_tab.open_file(str(path))
        page.cmb_solver_kind.setCurrentIndex(page.cmb_solver_kind.findData('bor'))
        page.cmb_units.setCurrentIndex(next(i for i in range(page.cmb_units.count()) if 'meter' in page.cmb_units.itemText(i).lower() and 'milli' not in page.cmb_units.itemText(i).lower()))
        page.cmb_freq_mode.setCurrentIndex(0); page.edit_freq_list.setText('3, 3.5')
        page.cmb_elev_mode.setCurrentIndex(1)
        for box, text in ((page.edit_elev_start, '0'), (page.edit_elev_stop, '90'), (page.edit_elev_step, '1'), (page.edit_bor_elev_list, '0')):
            box.setText(text)
        page.edit_output.setText(str(p.work / f'{name}.grim')); page.chk_export_after_solve.setChecked(True)
        page.btn_run.click()
        p.pump(lambda: (p.work / f'{name}.grim').exists() and page.btn_run.isEnabled(), 90, 'the solver')
        print('      ', page.lbl_status.text()[:200])
        files_[name] = (radius, along)
    tabs.setCurrentIndex(next(i for i in range(tabs.count()) if 'Assembly' in tabs.tabText(i))); p.pump()
    difference('spheres.grim', 'with.grim', 'without.grim')
    start_vehicle()
    seen_ = add_solid('spheres.grim', SPOTS_155, stand=True)
    print('      ', seen_, panel.next_step_label.text())
    field_ = build('spheres_built.grim') - BODY
    view, total = looks(AZ, EL), 0
    for at, normal in SKIN_155:
        at, normal = np.array(at), unit(np.array(normal, float))
        lit, rise = seen_from(view[0], at, normal, behind_block)
        layers = []
        for f in GHZ:
            share = sum(sign * space_['sphere'](f, (radius,)) * np.exp(2j * wavenumber(f) * along * rise) for sign, (radius, along) in zip((1, -1), files_.values()))
            layers.append((lit * share * np.exp(2j * wavenumber(f) * (view[0] @ at)))[..., None] * np.array([1., 1., 0.]))
        total = total + np.stack(layers, 2)
    off = np.abs(field_ - total).max() / np.abs(total).max()
    say(off < 1e-2, f'two spheres solved in the GHOST tab, stood up: {off:.1e} of the peak off the exact series, moved up their axis')


def moved_():
    from GRIM_Backend.datasets.transforms import translate_phase_center
    level = np.arange(0., 91.)
    high = [(h + .03, a, b) for h, a, b in ROUND_PART]           # drawn 0.03 m above the skin; its middle is to go to the skin
    for name, by in (('along the axis', (.03, 0., 0.)), ('up, as the guide has it', (0., 0., .03)), ('sideways', (0., .03, 0.))):
        for what, az, el in (('0 to 90', level, [0.]), ('-90 to 90', np.arange(-90., 91.), [0.]), ('all around', np.arange(0., 360., 2.), np.arange(0., 91., 2.))):
            file = lying('high.grim', az, el, high)
            grid = translate_phase_center(RcsGrid.load(p.work / file), x_m=by[0], y_m=by[1], z_m=by[2])
            file = f"moved_{name[:5].strip()}_{what.replace(' ', '_')}.grim"
            grid.save(p.work / file)
            start_vehicle()
            seen_ = add_solid(file, SPOTS_155, stand=True)
            if seen_['problem'] or not panel.build_button.isEnabled():
                told = seen_['problem'] or panel.next_step_label.text()
                say(name != 'along the axis', f"moved {name}, {what}: not built: {told}")
                continue
            off = np.abs(build(f'built_{file}') - BODY - WANTED).max() / np.abs(WANTED).max()
            say(off < 2e-3, f"moved {name}, {what}: built, {off:.1e} of the peak off | {[line for line in advice().splitlines() if 'moved' in line.lower() or 'lying' in line]}")


def names_():
    level = np.arange(0., 91.)
    for name, history in (('plain', 'solver=bor_mom_rcs'), ('replaced', 'solver=bor_mom_rcs replaced bolt'), ('misplaced', r'C:\misplaced\bolt.geo')):
        file = lying(f'{name}.grim', level, [0.], history=history)
        traits = response_traits(p.work / file)
        say('on its side' in traits, f'a history with "{history}": {sorted(traits)}')
    # A difference that is made in the Plotting tab, from datasets with such names, and saved there.
    for name in ('bolt replaced', 'bolt'):
        ghost(f'{name}.grim', level, [0.]); ghost(f'{name} less.grim', level, [0.], [(0., 0., 1e-9)])
        tabs.setCurrentIndex(0); p.pump()
        for file in (f'{name}.grim', f'{name} less.grim'):
            window._add_dataset_row(RcsGrid.load(p.work / file), Path(file).stem, 'loaded', file_name=str(p.work / file))
        names = dataset_names()
        window.table.clearSelection()
        from PySide6.QtCore import QItemSelectionModel
        for each in (f'{name}', f'{name} less'):
            row = names.index(each)
            window.table.selectionModel().select(window.table.model().index(row, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
        window.btn_coherent_sub.click(); p.pump(lambda: len(dataset_names()) > len(names), 20, 'the difference')
        new = dataset_names()[-1]
        grid = window.table.item(len(dataset_names()) - 1, 0).data(Qt.UserRole)
        grid.save(p.work / f'made {name}.grim')
        with np.load(p.work / f'made {name}.grim') as held:
            print('      ', repr(new), repr(str(held['history']))[-300:])
        say('on its side' in response_traits(p.work / f'made {name}.grim'), f'a difference made in Plotting of "{name}" and "{name} less"')
    tabs.setCurrentIndex(next(i for i in range(tabs.count()) if 'Assembly' in tabs.tabText(i))); p.pump()


def pair_():
    """A user has a disc with a bolt and one without it, as the guide says, and gives both to the window, not subtracted yet."""
    level, full = np.arange(0., 91.), np.arange(0., 360.)
    for sweep, az, el in (('0 to 90', level, [0.]), ('the looks of the vehicle', AZ, EL)):
        ghost('whole.grim', az, el, outline=WITH_BOLT); ghost('without.grim', az, el, [(0., 0., 1e-9)], outline=DISC)
        for stand in (False, True):
            start_vehicle()
            seen_ = add_solid('whole.grim', SPOTS_155, stand=stand, without='without.grim')
            parts = [(part.kind, part.name, str(part.placed)) for part in panel.vehicle_parts()]
            print('      ', stand, seen_, parts, panel.next_step_label.text())
            copies = [part for part in parts if part[0] == 'point']
            say(bool(seen_['problem']) or bool(copies), f"both files, {sweep}, and a CSV, Stand it up {'checked' if stand else 'as it is'}: "
                + (seen_['problem'] or f"added as {parts[1:]}"))
            if not seen_['problem'] and not copies and panel.build_button.isEnabled():
                try:
                    print('       built', f"{np.abs(build(f'pair{int(stand)}.grim') - BODY - WANTED).max() / np.abs(WANTED).max():.2g} of the peak off", advice()[:500])
                except RuntimeError as error:
                    print('       build:', str(error)[:300])


def off_by(output, wanted=None):
    wanted = WANTED if wanted is None else wanted
    return np.abs(build(output) - BODY - wanted).max() / np.abs(wanted).max()


def mouse(widget):
    """A click at the left edge of a widget, scrolled to where it can be seen."""
    from PySide6.QtCore import QPoint
    from PySide6.QtTest import QTest
    scroll = panel._part_scrolls.get('point') if hasattr(panel, '_part_scrolls') else None
    if scroll is not None and scroll.isAncestorOf(widget):
        scroll.ensureWidgetVisible(widget); p.pump()
    seen_ = widget.visibleRegion().boundingRect()
    if seen_.isEmpty() or not widget.isEnabled():
        raise RuntimeError(f'{widget} can not be clicked')
    QTest.mouseClick(widget, Qt.LeftButton, pos=QPoint(seen_.left() + 10, seen_.center().y()))
    settle()


def drop_(*names):
    from PySide6.QtCore import QMimeData, QPointF, QUrl
    from PySide6.QtGui import QDragEnterEvent, QDragMoveEvent, QDropEvent
    from PySide6.QtWidgets import QApplication
    on = space.scene_canvas
    at, handle, data = QPointF(on.mapTo(window, on.rect().center())), window.windowHandle(), QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(p.work / name)) for name in names])
    how = (Qt.DropAction.CopyAction | Qt.DropAction.MoveAction | Qt.DropAction.LinkAction, data, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier)
    enter = QDragEnterEvent(at.toPoint(), *how); QApplication.sendEvent(handle, enter)
    move = QDragMoveEvent(at.toPoint(), *how); move.setDropAction(enter.dropAction()); move.accept(); QApplication.sendEvent(handle, move)
    QApplication.sendEvent(handle, QDropEvent(at, *how)); settle()
    return ' '.join(panel.status_label.text().split())


def page_():
    level, full = np.arange(0., 91.), np.arange(0., 360.)
    controls = panel.vehicle_feature_controls['point']
    choice = controls['stand_up']
    state = lambda: (not choice.isHidden(), choice.box.isChecked(), panel.next_step_label.text())
    kept = lambda: panel.model.values.point_response_settings
    lying('sweep.grim', level, [0.]); lying('circle.grim', full, [0.]); lying('around.grim', full[::2], np.arange(-90., 91., 2.))
    start_vehicle()
    seen_ = add_solid('around.grim', SPOTS_155)
    panel.show_part('point', 'Bolt'); settle()
    say(not seen_['problem'] and state() == (True, False, 'Ready to build.'), f'a sphere of looks lies on its side unless the box is checked: {state()}')
    lies = off_by('page0.grim')
    mouse(choice.box)
    first = panel.next_step_label.text(), panel.build_button.isEnabled()
    stands = off_by('page1.grim')
    mouse(choice.box); again = off_by('page2.grim'); mouse(choice.box); back = off_by('page3.grim')
    say(lies > .1 and stands < 2e-3 and again == lies and back == stands, f'built as it lies {lies:.1e} of the peak off, checked {stands:.1e}, unchecked {again:.1e}, checked {back:.1e} | after the first click {first}')
    notes = [line for line in advice().splitlines() if 'lying' in line]
    print('       notes', notes, kept())
    file = p.work / 'bolted.assembly.json'
    panel.save_recipe_path(file); panel._recipe_dirty = False
    panel.clear_all(); settle()
    panel.load_recipe_path(file); settle(); panel.show_part('point', 'Bolt'); settle()
    say(state()[:2] == (True, True) and off_by('page4.grim') == stands, f'saved and opened: {state()} {kept()}')
    # Another file on the page: one that lies, one that stands, one that says nothing.
    ghost('stands.grim', full[::2], level, axis_el=90.)
    for name in ('sweep.grim', 'latch.grim'):
        if name == 'latch.grim':
            solved('latch.grim', step=5.)
        browse(controls['response'], name)
        print('      ', name, state(), choice.said.text(), kept())
        if name == 'sweep.grim':
            say(state() == (True, True, 'Ready to build.') and off_by('page5.grim') < 2e-3, 'another file that lies: the box stays checked')
        else:
            say(state()[1] and not panel.build_button.isEnabled() or 'left' in state()[2], f'a file that does not lie, with the box checked: {state()[2]}')
            mouse(choice.box)
            say(state() == (False, False, 'Ready to build.'), f'unchecked, the box goes: {state()}')
    # Mirrored: the copy across x stands, too.
    start_vehicle()
    table_rows = [SPOTS_155[1]]
    add_solid('sweep.grim', table_rows, stand=True, mirror='x')
    at, normal = SKIN_155[1]
    mirrored_ = (tuple(np.array(at) * (-1, 1, 1)), normal)
    both = truth([(at_, normal_, turned(normal_)) for at_, normal_ in ((at, normal), mirrored_)], behind_block)
    say(off_by('page6.grim', both) < 2e-3, f"mirrored across x: {[(part.name, str(part.placed)) for part in panel.vehicle_parts()]}")
    # The same files again, corrected meanwhile: the part is updated and still stands.
    start_vehicle()
    add_solid('sweep.grim', SPOTS_155[:2], stand=True, name='sweep')
    lying('sweep.grim', level, [0.])
    (p.work / 'sweep.csv').write_text('x,y,z\n' + ''.join(','.join(repr(float(v)) for v in np.divide(row, INCH)) + '\n' for row in SPOTS_155))
    print('      ', drop_('sweep.grim', 'sweep.csv'), [(part.name, str(part.placed)) for part in panel.vehicle_parts()], kept())
    say(off_by('page7.grim') < 2e-3, 'its files dropped again: the part has the new points and still stands')
    # A part that stayed where it was solved gets its points on its page.
    start_vehicle()
    p.on_dialog['SolidDialog'] = lambda dialog: (dialog.pickers['response'].set_path(str(p.work / 'sweep.grim')), dialog.pickers['response'].editing_finished.emit(),
                                                 say(not dialog.form.isRowVisible(dialog.stand_up), 'without points the window does not ask'), dialog.accept())[-1] or dialog.result()
    panel.add_part_actions['piece'].trigger(); settle()
    print('      ', [(part.kind, part.name, str(part.placed)) for part in panel.vehicle_parts()], panel.next_step_label.text())
    browse(panel.piece_page.csv, 'sweep.csv')
    print('      ', [(part.kind, part.name, str(part.placed)) for part in panel.vehicle_parts()], state())
    say(state()[:2] == (True, False) and 'Stand it up' in state()[2], 'points on the page of a part that stayed in place: the page asks')
    mouse(choice.box)
    say(state()[2] == 'Ready to build.' and off_by('page8.grim') < 2e-3, f'checked there: {state()}')


def script_():
    from GRIM_Backend.assembly.headless import Vehicle
    level = np.arange(0., 91.)
    lying('sweep.grim', level, [0.]); lying('around.grim', np.arange(0., 360., 2.), np.arange(-90., 91., 2.))
    (p.work / 'bolts.csv').write_text('x,y,z\n' + ''.join(','.join(repr(float(v)) for v in np.divide(row, INCH)) + '\n' for row in SPOTS_155))

    def vehicle():
        found = Vehicle(p.work / 'body.grim', p.work / 'body.stl', units='inches', mesh_units='meters')
        found.values.body_turn_deg = getattr(panel.model.values, 'body_turn_deg', None)
        return found

    start_vehicle(); add_solid('sweep.grim', SPOTS_155, stand=True); by_window = build('by_window.grim')
    values = panel.model.values
    made = vehicle()
    for key in ('nose_azimuth_deg', 'body_turn_deg', 'axis_az_deg'):
        if hasattr(values, key) and hasattr(made.values, key):
            setattr(made.values, key, getattr(values, key))
    print('      ', made.add_3d_part(p.work / 'sweep.grim', p.work / 'bolts.csv', name='Bolt', stand_up=True))
    made.build(p.work / 'by_script.grim', acknowledge_warnings=True)
    same = np.abs(field('by_script.grim') - by_window).max() / np.abs(by_window).max()
    say(same < 1e-12, f'by script and in the window: {same:.1e} apart')
    for what, call in (('no points, stand_up=True', lambda: vehicle().add_3d_part(p.work / 'sweep.grim', stand_up=True)),
                       ('no points, mirror="x"', lambda: vehicle().add_3d_part(p.work / 'sweep.grim', mirror='x')),
                       ('no points, onto_surface=True', lambda: vehicle().add_3d_part(p.work / 'sweep.grim', onto_surface=True)),
                       ('one sweep, not stood up', lambda: vehicle().add_3d_part(p.work / 'sweep.grim', p.work / 'bolts.csv')),
                       ('all looks, not stood up', lambda: vehicle().add_3d_part(p.work / 'around.grim', p.work / 'bolts.csv')),
                       ('stand_up="yes"', lambda: vehicle().add_3d_part(p.work / 'sweep.grim', p.work / 'bolts.csv', stand_up='yes')),
                       ('stand_up=1', lambda: vehicle().add_3d_part(p.work / 'sweep.grim', p.work / 'bolts.csv', stand_up=1))):
        try:
            told = call()
            print('      ', what, '->', told)
            if what == 'no points, stand_up=True':
                say('stand_up' in told or 'Stand it up' in told, 'a script that asks to stand up a part without points is told that nothing was stood up')
        except (ValueError, TypeError) as error:
            print('      ', what, '-> refused:', type(error).__name__, error)


def looks_():
    """Pictures of the window and the page, also narrow."""
    level = np.arange(0., 91.)
    lying('sweep.grim', level, [0.]); solved('latch.grim', step=5.)
    shots = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None
    themes = ('Dark', 'Windows Classic', 'Colorful', 'Neutral Dark')
    for theme in themes:
        window._apply_application_palette(theme, persist=False); p.pump()
        for wide in ((1600, 1000), (1100, 760)):
            window.resize(*wide); p.pump()
            start_vehicle()

            def shot(dialog):
                dialog.pickers['response'].set_path(str(p.work / 'sweep.grim')); dialog.pickers['response'].editing_finished.emit()
                dialog.csv.set_path(str(p.work / 'Bolt.csv')); dialog.csv.editing_finished.emit()
                dialog.adjustSize(); dialog.layout().activate(); p.pump()
                choice = dialog.stand_up
                told = cut(choice, dialog)
                say(not told, f'{theme}, {wide[0]} wide, the window: nothing is cut off {told}')
                if shots: dialog.grab().save(str(shots / f'dialog_{theme.replace(" ", "_")}_{wide[0]}.png'))
                choice.box.setChecked(True); dialog.accept()
                return dialog.result()

            (p.work / 'Bolt.csv').write_text('x,y,z\n' + ''.join(','.join(repr(float(v)) for v in np.divide(row, INCH)) + '\n' for row in SPOTS_155))
            p.on_dialog['SolidDialog'] = shot
            panel.add_part_actions['piece'].trigger(); settle()
            panel.show_part(*[(part.kind, part.name) for part in panel.vehicle_parts()][1]); settle()
            told = cut(panel.vehicle_feature_controls['point']['stand_up'])
            say(not told, f'{theme}, {wide[0]} wide, the page: nothing is cut off {told}')
            if shots: window.grab().save(str(shots / f'page_{theme.replace(" ", "_")}_{wide[0]}.png'))
            if theme == 'Dark':
                browse(panel.vehicle_feature_controls['point']['response'], 'latch.grim')
                told = cut(panel.vehicle_feature_controls['point']['stand_up'])
                say(not told, f'{theme}, {wide[0]} wide, the page of a file that does not lie: nothing is cut off {told}')
                if shots: window.grab().save(str(shots / f'other_{theme.replace(" ", "_")}_{wide[0]}.png'))


# A round body of GHOST has its top toward +y in the axes of a model, so it lies toward the part's own +Y.
LYING_155 = [((0., h, 0.), axis, SMALL * share) for h, a, b in ROUND_PART for axis, share in (((0., 1., 0.), a), ((1., 0., 0.), b), ((0., 0., 1.), b))]


def wanted_(lies=False, rows_=None, one_sided=True, mirror=None, shadow=True):
    """The exact field of the copies, of the part as it stands or as it lies."""
    before = list(WIRES)
    places = []
    for at, normal in (SKIN_155 if rows_ is None else [SKIN_155[i] for i in rows_]):
        places.append((at, normal, turned(normal)))
        if mirror:
            flip = np.diag([-1. if each == mirror else 1. for each in 'xyz'])
            places.append((flip @ np.array(at), flip @ np.array(normal, float), flip @ turned(normal)))
    try:
        WIRES[:] = LYING_155 if lies else before
        return truth(places, behind_block if shadow else None, one_sided=one_sided)
    finally:
        WIRES[:] = before


def pick_(combo, data):
    """An entry of a list as the mouse picks it: only that counts for the page."""
    index = combo.findData(data)
    combo.setCurrentIndex(index); combo.activated.emit(index)
    settle()


def everywhere_():
    """Seen from every direction in the file."""
    for name, az, el in (('0 to 90', np.arange(0., 91.), [0.]), ('0 to 359', np.arange(0., 360.), [0.]), ('-180 to 180', np.arange(-180., 181.), [0.]),
                         ('all looks', np.arange(0., 360., 2.), np.arange(-90., 91., 2.)), ('up and down', [0.], np.arange(-90., 91.))):
        file = lying(f"every_{name.replace(' ', '_')}.grim", az, el)
        start_vehicle()
        add_solid(file, SPOTS_155, stand=True)
        panel.show_part('point', 'Bolt'); settle()
        panel.shadow.setChecked(False)
        pick_(panel.vehicle_feature_controls['point']['model'], False)
        say(panel.model.values.point_response_settings['Bolt']['one_sided'] is False, f'{name}: the page takes "Every direction in the file"')
        half = name in ('0 to 90', 'up and down')          # these hold nothing from below the skin
        try:
            built = build(f'built_{file}') - BODY
        except RuntimeError as error:
            say(half, f'every direction, {name}: refused: {str(error)[:260]}')
            continue
        wanted = wanted_(one_sided=half, shadow=False)
        print('       told:', [line for line in advice().splitlines() if 'Bolt' in line or 'elevation' in line][:4])
        off = np.abs(built - wanted).max() / np.abs(wanted).max()
        if off > 2e-3:
            view = looks(AZ, EL)[0]
            for i, (at, normal) in enumerate(SKIN_155):
                rise = view @ unit(np.array(normal, float))
                part = np.abs(built - wanted).max((-1, -2))
                print(f'       copy {i}: worst where its skin is seen from outside {part[rise > .02].max() / np.abs(wanted).max():.1e}, from behind {part[rise < -.02].max() / np.abs(wanted).max():.1e}')
            outside = wanted_(one_sided=True, shadow=False)
            print(f'       off from only the looks from outside the skin: {np.abs(built - outside).max() / np.abs(outside).max():.1e}')
        say(off < 2e-3, f"every direction, {name}: {off:.1e} of the peak off {'the looks from outside the skin' if half else 'all looks'}")


def after_():
    """Files that Plotting changed before they came here: either right, or GRIM doesn't offer to stand them up."""
    from GRIM_Backend.datasets import transforms
    level, full = np.arange(0., 91.), np.arange(0., 360.)
    lying('sweep.grim', level, [0.]); lying('circle.grim', full, [0.])
    grid = lambda name: RcsGrid.load(p.work / f'{name}.grim')
    made = {}

    def make(name, function):
        try:
            result = function()
        except Exception as error:
            print('       no', name, type(error).__name__, str(error)[:120]); return
        result.save(p.work / f'after_{name}.grim'); made[name] = result

    g = grid('circle')
    make('crop', lambda: transforms.crop_dataset(g, azimuth_range=(0., 90.)))
    make('shift 90', lambda: g.shift_azimuth(90.))
    make('shift 180', lambda: g.shift_azimuth(180.))
    make('swap', lambda: g.swap_elevation_azimuth())
    make('mirror', lambda: g.mirror_about_azimuth(0.))
    make('offset', lambda: transforms.offset_db(grid('sweep'), 6.))
    make('wrap', lambda: g.wrap_azimuth('-180-180'))
    make('decimate', lambda: transforms.decimate_axis(grid('sweep'), axis='azimuth', factor=2))
    make('gate', lambda: transforms.time_gate(grid('sweep'), start_m=-.5, stop_m=.5))
    for name in made:
        traits = response_traits(p.work / f'after_{name}.grim')
        start_vehicle()
        seen_ = add_solid(f'after_{name}.grim', SPOTS_155, stand=True)
        if not seen_['row'] or seen_['problem'] or not panel.build_button.isEnabled():
            print('      ', name, '| on its side' if 'on its side' in traits else '| not on its side', '|', seen_['problem'] or panel.next_step_label.text())
            say(name not in ('crop', 'offset'), f'{name}: not stood up')
            continue
        scale = 10 ** .3 if name == 'offset' else 1.
        off = off_by(f'built_after_{name}.grim', scale * WANTED)
        print('      ', name, f'{off:.1e} of the peak off', [line for line in advice().splitlines() if 'lying' in line])
        if name not in ('gate', 'shift 180', 'decimate'):
            say(off < 2e-3, f'{name}: stood up, {off:.1e} of the peak off')


def slanted_():
    """Around a tube that leans to two sides: the outward directions point anywhere."""
    lying('sweep.grim', np.arange(0., 91.), [0.])
    lean = [np.radians(25.), np.radians(-35.)]
    tilt = (np.array([[1, 0, 0], [0, np.cos(lean[0]), -np.sin(lean[0])], [0, np.sin(lean[0]), np.cos(lean[0])]])
            @ np.array([[np.cos(lean[1]), 0, np.sin(lean[1])], [0, 1, 0], [-np.sin(lean[1]), 0, np.cos(lean[1])]]))
    write_stl('slant.stl', tube_body() @ tilt.T)
    draw = np.random.default_rng(5)
    places = []
    for strip, y in zip(draw.permutation(72)[:20], draw.uniform(-.45, .45, 20)):      # the middle of a flat strip of the 72
        a = 2 * np.pi * (strip + .5) / 72
        places.append((tilt @ (np.array([np.sin(a), 0., np.cos(a)]) * .2 * np.cos(np.pi / 72) + [0, y, 0]), tilt @ np.array([np.sin(a), 0., np.cos(a)])))
    start_vehicle('slant.stl')
    seen_ = add_solid('sweep.grim', [at for at, _ in places], stand=True)
    print('      ', seen_, panel.next_step_label.text())
    off = off_by('slanted.grim', truth([(at, normal, turned(normal)) for at, normal in places]))
    say(off < 2e-3, f'20 copies around a tube that leans to two sides: {off:.1e} of the peak off')


def advice_():
    """What GRIM advises when the file has too few looks, followed to the letter."""
    level = np.arange(0., 91.)
    for name, az, el in (('a sweep from 0 to 90', level, [0.]), ('that, solved at elevations -90 to 90 as well', level, np.arange(-90., 91., 1.)), ('azimuths 0 to 180', np.arange(0., 181.), [0.])):
        file = lying(f"advice_{len(name)}.grim", az, el)
        start_vehicle(); add_solid(file, SPOTS_155, stand=True)
        panel.show_part('point', 'Bolt'); settle()
        pick_(panel.vehicle_feature_controls['point']['model'], False); panel.shadow.setChecked(False); settle()
        try:
            build(f'built_{file}'); print('      ', name, '-> built')
        except RuntimeError as error:
            print('      ', name, '->', str(error)[:260])


def upright_():
    """A run script can have the axis up in the first place."""
    file = lying('upright.grim', np.arange(0., 360., 2.), np.arange(0., 91., 2.), axis_el=90.)
    print('      ', sorted(response_traits(p.work / file)))
    start_vehicle()
    seen_ = add_solid(file, SPOTS_155, stand=True)
    say(not seen_['row'], f"solved with its axis up: the window does not say that it lies: {seen_}")
    if not seen_['problem']:
        say(off_by('upright_built.grim') < 2e-3, 'and it is right as it is')


def dropped_():
    level = np.arange(0., 91.)
    lying('fastener.grim', level, [0.]); lying('around.grim', np.arange(0., 360., 2.), np.arange(-90., 91., 2.))
    (p.work / 'fastener.csv').write_text('x,y,z\n' + ''.join(','.join(repr(float(v)) for v in np.divide(row, INCH)) + '\n' for row in SPOTS_155))
    shutil.copy(p.work / 'fastener.csv', p.work / 'around.csv')
    choice = panel.vehicle_feature_controls['point']['stand_up']
    for name in ('fastener', 'around'):
        start_vehicle()
        asked = []
        p.on_dialog['SolidDialog'] = lambda dialog: (asked.append((dialog.form.isRowVisible(dialog.stand_up), dialog.stand_up.box.isChecked(), dialog.stand_up.said.text())),
                                                     dialog.accept(), asked.append(dialog.problem.text() if dialog.problem.isVisibleTo(dialog) else ''),
                                                     dialog.stand_up.box.click() if asked[-1] else None, dialog.accept() if asked[-1] else None, dialog.result())[-1]
        told = drop_(f'{name}.grim', f'{name}.csv')
        print('       the window that opened:', asked)
        parts = [(part.kind, part.name, str(part.placed)) for part in panel.vehicle_parts()][1:]
        print('      ', told, parts, '| next:', panel.next_step_label.text())
        say(len(parts) == 1 and parts[0][0] == 'point' and (asked and asked[0][:2] == (True, False) or 'lying' in told), f'{name}: dropped with its points, GRIM says that it lies')
        panel.show_part(*parts[0][:2]); settle()
        if not choice.box.isChecked():
            mouse(choice.box)
        say(off_by(f'dropped_{name}.grim') < 2e-3, f'checked: right; {panel.next_step_label.text()}')


def commands_():
    """The saved vehicle, built by command line without the window."""
    import subprocess
    lying('fastener.grim', np.arange(0., 91.), [0.])
    start_vehicle(); add_solid('fastener.grim', SPOTS_155, stand=True)
    by_window = build('by_window.grim')
    file = p.work / 'fastened.assembly.json'
    panel.save_recipe_path(file); panel._recipe_dirty = False
    print('       saved:', json.dumps(json.loads(file.read_text()).get('point_response_settings', json.loads(file.read_text())))[:300])
    before = (p.work / 'by_window.grim').stat().st_mtime_ns
    # The same output name would be the window's own file: build into another one.
    text = file.read_text().replace('by_window.grim', 'by_command.grim')
    (p.work / 'by_command.assembly.json').write_text(text)
    done = subprocess.run([sys.executable, '-W', 'ignore', '-m', 'GRIM_Backend.assembly.headless', 'run', str(p.work / 'by_command.assembly.json')], capture_output=True, text=True, timeout=100)
    print('      ', done.returncode, (done.stdout + done.stderr)[-500:])
    out = p.work / 'by_command.grim'
    say(done.returncode == 0 and out.exists() and np.abs(field('by_command.grim') - by_window).max() <= 1e-12 * np.abs(by_window).max() and (p.work / 'by_window.grim').stat().st_mtime_ns == before, 'built by command line: the same field')


def files_():
    """What the two versions need for `keep` and `opened`."""
    kept_ = Path(os.environ['KEPT'])
    return kept_, dict(circle=(np.arange(0., 360., 2.), np.arange(-90., 91., 2.)), sweep=(np.arange(0., 91.), [0.]))


def keep_():
    """With an older GRIM: vehicles with a part that lies, saved and built there (KEPT: the folder)."""
    kept_, files = files_()
    kept_.mkdir(parents=True, exist_ok=True)
    for name in ('body.grim', 'body.stl'):
        shutil.copy(p.work / name, kept_ / name)
    for name, (az, el) in files.items():
        lying(f'{name}.grim', az, el); shutil.copy(p.work / f'{name}.grim', kept_ / f'{name}.grim')
        start_vehicle()
        browse(panel.base_picker, 'body.grim')
        panel.base_picker.set_path(str(kept_ / 'body.grim')); panel.base_picker.editing_finished.emit(); settle()
        panel.surface_picker.set_path(str(kept_ / 'body.stl')); panel.surface_picker.editing_finished.emit(); settle()
        for key in ('nose_azimuth_deg', 'body_turn_deg'):
            print('      ', key, getattr(panel.model.values, key, None))
        (kept_ / f'{name}.csv').write_text('x,y,z\n' + ''.join(','.join(repr(float(v)) for v in np.divide(row, INCH)) + '\n' for row in SPOTS_155))

        def answer(dialog, name=name):
            for picker, file in ((dialog.pickers['response'], f'{name}.grim'), (dialog.csv, f'{name}.csv')):
                picker.set_path(str(kept_ / file)); picker.editing_finished.emit()
            dialog.name_edit.setText('Bolt'); dialog.accept()
            print('       window:', dialog.problem.text() if dialog.problem.isVisibleTo(dialog) else 'added')
            if dialog.result() != 1:
                dialog.reject()
            return dialog.result()

        p.on_dialog['SolidDialog'] = answer
        panel.add_part_actions['piece'].trigger(); settle()
        print('      ', name, [(part.kind, part.name, str(part.placed)) for part in panel.vehicle_parts()], panel.next_step_label.text())
        panel.save_recipe_path(kept_ / f'{name}.assembly.json'); panel._recipe_dirty = False
        if len(panel.vehicle_parts()) > 1 and panel.build_button.isEnabled():
            try:
                np.save(kept_ / f'{name}.npy', build(f'kept_{name}.grim'))
                print('       built')
            except RuntimeError as error:
                print('       build:', str(error)[:300])


def opened_():
    """With the new GRIM: those vehicles again."""
    kept_, files = files_()
    choice = panel.vehicle_feature_controls['point']['stand_up']
    for name in files:
        panel._recipe_dirty = False
        panel.clear_all(); settle()
        panel.load_recipe_path(kept_ / f'{name}.assembly.json'); settle()
        parts = [(part.kind, part.name, str(part.placed)) for part in panel.vehicle_parts()]
        if len(parts) < 2:
            print('      ', name, 'had no part:', parts); continue
        panel.show_part('point', 'Bolt'); settle()
        print('      ', name, parts, panel.next_step_label.text(), 'box', not choice.isHidden(), choice.box.isChecked())
        say(not choice.isHidden() and not choice.box.isChecked(), f'{name}: the older vehicle has the box, unchecked')
        if (kept_ / f'{name}.npy').exists():
            same = np.abs(build(f'opened_{name}.grim') - np.load(kept_ / f'{name}.npy')).max()
            say(same == 0., f'{name}: built as before, {same:.1e} apart; it says: {[line for line in advice().splitlines() if "lying" in line]}')
        mouse(choice.box)
        say(off_by(f'opened_{name}_up.grim') < 2e-3, f'{name}: checked: right')


def random_(count):
    """Any order of clicks: the build always is what the page shows, against exact fields."""
    import random
    seed = int(os.environ.get('SEED', '1'))
    pick = random.Random(seed)
    lying('sweep.grim', np.arange(0., 91.), [0.]); lying('circle.grim', np.arange(0., 360.), [0.]); lying('around.grim', np.arange(0., 360., 2.), np.arange(-90., 91., 2.))
    solved('stands.grim', step=2.)              # the same part, standing, as SENTRi writes it
    controls, choice = panel.vehicle_feature_controls['point'], panel.vehicle_feature_controls['point']['stand_up']
    start_vehicle()
    now = dict(file='sweep', stand=True, one_sided=True, mirror=None, rows=list(range(6)))
    add_solid('sweep.grim', SPOTS_155, stand=True)
    panel.show_part('point', 'Bolt'); settle()
    builds = refused = 0
    for step in range(count):
        for _ in range(pick.randint(1, 3)):
            do = pick.choice(['box', 'box', 'file', 'file', 'sided', 'mirror', 'mirror off', 'points', 'reopen', 'drop', 'again'])
            if do == 'box' and not choice.isHidden():
                mouse(choice.box); now['stand'] = not now['stand']
            elif do == 'file':
                now['file'] = pick.choice(['sweep', 'circle', 'around', 'stands'])
                browse(controls['response'], f"{now['file']}.grim")
            elif do == 'sided':
                now['one_sided'] = not now['one_sided']
                pick_(controls['model'], now['one_sided'])
            elif do == 'mirror':
                now['mirror'] = pick.choice('xxxyz')
                if not controls['mirror'].box.isChecked():
                    controls['mirror'].box.click()
                controls['mirror'].axes[now['mirror']].click()
            elif do == 'mirror off' and controls['mirror'].box.isChecked():
                controls['mirror'].box.click(); now['mirror'] = None
            elif do == 'points':
                now['rows'] = sorted(pick.sample(range(6), pick.randint(1, 6)))
                same = pick.random() < .4                    # the same file, corrected in another program, or another one
                csv_ = Path(controls['csv'].path()).name if same else f'Bolt_{step}.csv'
                (p.work / csv_).write_text('x,y,z\n' + ''.join(','.join(repr(float(v)) for v in np.divide(SPOTS_155[i], INCH)) + '\n' for i in now['rows']))
                if same or csv_ == Path(controls['csv'].path()).name:         # GRIM says that it was changed, and offers to read it again
                    panel._update_workflow_readiness(); settle()
                    if not controls['fix'].isHidden():
                        mouse(controls['fix'])
                else:
                    browse(controls['csv'], csv_)
            elif do == 'reopen':
                file = p.work / f'random_{step}.assembly.json'
                panel.save_recipe_path(file); panel._recipe_dirty = False; panel.clear_all(); settle(); panel.load_recipe_path(file)
            elif do == 'drop' and now['file'] != 'stands':
                shutil.copy(p.work / f"{now['file']}.grim", p.work / 'Bolt.grim')
                continue
            elif do == 'again':
                panel.show_part('body', ''); settle(); panel.show_part('point', 'Bolt')
            settle()
            if not panel.vehicle_feature_controls['point']['form'].isVisibleTo(window):
                panel.show_part('point', 'Bolt'); settle()
        lies = now['file'] != 'stands'
        shown = not choice.isHidden()
        if shown != (lies or now['stand']) or shown and choice.box.isChecked() != now['stand']:
            say(False, f'step {step}: the box is not as it was left: shown {shown}, checked {choice.box.isChecked()}, {now}'); continue
        next_ = panel.next_step_label.text()
        may = lies and now['stand'] or not lies and not now['stand'] or now['file'] == 'around'
        if not may:
            refused += 1
            if panel.build_button.isEnabled() and now['file'] != 'circle':
                say(False, f'step {step}: could be built: {now} {next_}')
            continue
        if not panel.build_button.isEnabled():
            refused += 1
            if not (now['mirror'] and 'the surface' in next_):              # the block isn't the same on both sides of y and z
                say(False, f'step {step}: could not be built: {now} {next_}')
            continue
        # From behind its skin the deck hides a part, too, which my exact field does not know.
        panel.shadow.setChecked(now['one_sided'] and pick.random() < .7); settle()
        try:
            found = build(f'random_{step}.grim') - BODY
        except TimeoutError as error:
            say(False, f"step {step}: {error}: {now} | {panel.next_step_label.text()} | {panel.status_label.text()} | enabled {panel.build_button.isEnabled()} | thread {panel._thread} | {dataset_names()[-2:]}")
            break
        except RuntimeError as error:
            # The file of a part that stands on the skin names its looks by azimuth.
            missing = not now['one_sided'] and ('azimuths 0 to 180 deg' if lies and now['stand'] else 'elevations -90 to 90 deg') in str(error)
            if not missing:
                say(False, f'step {step}: {now} {str(error)[:300]}')
            refused += 1
            continue
        builds += 1
        shadow = panel.shadow.isChecked()
        half = not now['one_sided'] and now['file'] in ('sweep', 'stands')
        wanted = wanted_(lies and not now['stand'], now['rows'], now['one_sided'] or half, now['mirror'], shadow)
        off = np.abs(found - wanted).max() / max(np.abs(wanted).max(), 1e-12)
        if off > 5e-3:
            say(False, f'step {step}: {off:.1e} of the peak off: {now}')
    say(True, f'random seed {seed}: {count} steps, {builds} built and compared, {refused} refused')


def cut(widget, inside=None):
    """The words of a widget that have less room than they need, or lie outside of what can be seen."""
    from PySide6.QtCore import QPoint
    from PySide6.QtWidgets import QCheckBox, QLabel
    found = []
    for each in widget.findChildren(QLabel) + widget.findChildren(QCheckBox):
        if each.isVisibleTo(widget):
            if inside is None:
                seen_ = each.visibleRegion().boundingRect().width()
            else:                       # a window that is not on the screen yet
                left = each.mapTo(inside, QPoint(0, 0)).x()
                seen_ = min(left + each.width(), inside.width()) - max(left, 0)
            if min(each.width(), seen_) < each.sizeHint().width() - 1:
                found.append((each.text(), each.width(), seen_, each.sizeHint().width()))
    return found


PARTS_155 = {'sweeps': sweeps_, 'coarse': coarse_, 'solver': solver_, 'moved': moved_, 'names': names_, 'pair': pair_, 'page': page_, 'script': script_, 'looks': looks_, 'everywhere': everywhere_, 'upright': upright_, 'after': after_, 'slanted': slanted_, 'advice': advice_, 'dropped': dropped_, 'commands': commands_,
             'keep': keep_, 'opened': opened_, 'random': random_}
for part_155 in mine_155 or [each for each in PARTS_155 if each not in ('keep', 'opened', 'random')] + ['random=40']:
    print('##', part_155, flush=True)
    began = time.time()
    name_155, _, count_155 = part_155.partition('=')
    with p.step(part_155):
        PARTS_155[name_155](*[int(count_155)] if count_155 else [])
    print(f'--- {part_155}: {time.time() - began:.0f} s', flush=True)
for problem in p.problems:
    wrong += 1
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-1500:])
print(f'=== {wrong} WRONG')
sys.stdout.flush()
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
from probe_kit import leave
leave(1 if wrong else 0)
