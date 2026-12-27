"""UPD-125: a part, a groove and a part in place, all solved away from their origin, moved with Phase Center in the window and assembled.

    PYTHONPATH=orchestration/checks python window_route.py CHECKOUT OUT GROOVES

GROOVES is the folder that groove_files.py wrote. The 3-D part is three short wires over a plate, "solved" with and without them as
SENTRi writes it, in a model whose origin is not where the part sits. Everything after that is done in the window: Coherent -,
Phase Center in inches, Save, + Add part, Build vehicle. The results are compared with the exact field of the part at its places.
"""
import shutil
import sys
import time
from pathlib import Path

here = Path(__file__).resolve()
copies = (here.parents[1] / 'UPD-123' / 'copies.py').read_text(encoding='utf-8')
exec(compile(copies[:copies.index('began = time.time()')], str(here.parents[1] / 'UPD-123' / 'copies.py'), 'exec'))
from PySide6.QtCore import Qt

began = time.time()
OFF = np.array((.3, -.2, .1)) * INCH         # where the part sits in the model that was solved
for file in Path(sys.argv[3]).glob('*.grim'):
    shutil.copy(file, p.work / file.name)


def verdict(what, fine, detail=''):
    print('right' if fine else 'WRONG', f'{what}:', detail)


def table_of(name, wires, plate_at):
    phi, theta = np.arange(0., 361.), np.arange(0., 91.)
    d, v, h = looks(phi, 90. - theta, (90., 0, 0))
    lines = [f'rcs_{c}_dBsm,efield_phase_{c}_deg' for c in ('pp', 'tt', 'pt', 'tp')]
    column, blocks = [1, 0, 2, 2], []
    for ghz in GHZ:
        plate = (.05 * np.exp(1j * .3) * np.exp(2j * wavenumber(ghz) * (d @ plate_at)))[..., None] * np.array([1., 1., .1])
        f = np.sqrt(4 * np.pi) * (seen((d, v, h), ghz, wires or [(np.zeros(3), (0, 0, 1), 0)], at=plate_at) + plate)[..., column]
        a, t = np.meshgrid(phi, theta, indexing='ij')
        cells_ = np.stack([20 * np.log10(np.abs(f)), np.degrees(np.angle(f))], -1).reshape(a.size, -1)
        blocks.append(np.column_stack([np.full(a.size, 1000 * ghz), t.ravel(), a.ravel(), cells_]))
    np.savetxt(p.work / 'table.csv', np.concatenate(blocks), delimiter=',', header='freq_MHz,theta_deg,phi_deg,' + ','.join(lines), comments='', fmt='%.17g')
    RcsGrid.read_SENTRi(str(p.work / 'table.csv')).convert_sentri_elevation_to_grim().save(p.work / name)


def row_of(name):
    return next(r for r in range(window.table.rowCount()) if window.table.item(r, 0).text() == name)


def idle():
    return not (window._background_job_active() or getattr(window, '_isar_busy', False) or getattr(window, '_ordinary_plot_pending', False))


def press(button, *names):
    """Click datasets in this order and press a button. Returns the name of the new row."""
    from PySide6.QtTest import QTest
    tabs.setCurrentIndex(0)
    window.table.clearSelection()
    for index, name in enumerate(names):
        item = window.table.item(row_of(name), 0)
        window.table.scrollToItem(item)
        QTest.mouseClick(window.table.viewport(), Qt.LeftButton, Qt.ControlModifier if index else Qt.NoModifier, window.table.visualItemRect(item).center())
    p.pump(button.isEnabled, 10, button.text())
    before = window.table.rowCount()
    button.click()
    p.pump(idle, what=button.text())
    return window.table.item(before, 0).text() if window.table.rowCount() > before else None


def move(name, inches, file):
    """Phase Center with these inches, then Save under this name."""
    def answer(dialog):
        dialog.combo_unit.setCurrentText('in')
        for spin, value in zip(dialog.spins, inches):
            spin.setValue(value)
        dialog.accept()
        return dialog.result()
    p.on_dialog['PhaseCenterDialog'] = answer
    made = press(window.btn_phase_center, name)
    p.files.append(p.work / file)
    press(window.btn_dataset_save, made)
    print(f'    {made!r} saved as {file}:', (p.work / file).is_file(), '|', window.status.currentMessage()[:120])
    return made


def assembly():
    tabs.setCurrentIndex(next(i for i in range(tabs.count()) if 'Assembly' in tabs.tabText(i)))
    p.pump()


def said_about_moves():
    return [line for line in advice().splitlines() if 'Phase Center' in line]


table_of('with.grim', WIRES, OFF), table_of('without_.grim', [], OFF)
(p.work / 'with.grim').rename(p.work / 'part_with.grim'), (p.work / 'without_.grim').rename(p.work / 'part_without.grim')
for file in Path(sys.argv[3]).glob('*.grim'):
    shutil.copy(file, p.work / file.name)
body_file('body.grim')
write_stl('body.stl', deck_body())
BODY = field('body.grim')
print('solved', round(time.time() - began, 1), 's', flush=True)

DECK = [((.05, -.1, .1), UP, 0.), ((-.1, -.3, .1), UP, 250.), ((.1, .35, .4), UP, None), ((.1, -.2, -.1), (0, 0, -1), 40.), ((-.2, -.3, .02), (-1, 0, 0), None),
        ((.2, .3, .3), (1, 0, 0), 90.)]
with p.step('the part, subtracted and moved in Plotting'):
    window._handle_files_dropped([str(p.work / f'{n}.grim') for n in ('part_with', 'part_without')])
    p.pump(lambda: window.table.rowCount() == 2 and idle(), what='loading')
    difference = press(window.btn_coherent_sub, 'part_with', 'part_without')
    print('    subtracted:', difference)
    p.files.append(p.work / 'latch_off.grim')
    press(window.btn_dataset_save, difference)
    move(difference, OFF / INCH, 'latch_fixed.grim')

with p.step('copies of it'):
    assembly()
    for file in ('latch_off.grim', 'latch_fixed.grim'):
        start_vehicle()
        print('window:', add_copies('latch', file, rows(DECK), 'x,y,z,angle'), '| next:', panel.next_step_label.text())
        added = build(f'deck_{file}') - BODY
        if file == 'latch_fixed.grim':
            right('six copies of the moved part on top, below and on the sides', added, truth(of(DECK), behind_block), 1e-3)
        else:
            want = truth(of(DECK), behind_block)
            print(f'    not moved: off by {np.abs(added - want).max() / np.abs(want).max():.2f} of the peak, nothing is said:', not said_about_moves())
    verdict('the build says how far the part was moved', any('0.3, -0.2, 0.1' in line for line in said_about_moves()), said_about_moves())
    panel.show_part('point', 'latch')
    getattr(panel.vehicle_feature_controls['point']['mirror'], 'box', panel.vehicle_feature_controls['point']['mirror']).setChecked(True)
    settle()
    try:
        flip = np.diag([-1., 1., 1.])
        images = [(flip @ np.array(at), flip @ np.array(normal, float), flip @ turned(normal, angle)) for at, normal, angle in DECK]
        right('with mirror images', build('mirrored.grim') - BODY, truth(of(DECK) + images, behind_block), 1e-3)
    except Exception as error:
        print('    mirrored:', type(error).__name__, str(error)[:300])

with p.step('a part in place'):
    # Solved in the vehicle's axes, but about a point of its own: the wires are at PLACE, the origin of the solve is too.
    PLACE = np.array((2., -4., 4.)) * INCH
    phi = np.arange(0., 361., 5.)
    levels = np.arange(-90., 91., 5.)
    view = looks(phi, levels)
    def alone(at):
        return np.stack([seen(view, g, at=at) for g in GHZ], 2)
    RcsGrid(phi, levels, GHZ, list(POLS), rcs=np.sqrt(4 * np.pi) * alone(0 * PLACE), units=SIGMA_3D, extra=GHOST_FIELD).save(p.work / 'inlet_own.grim')
    tabs.setCurrentIndex(0)
    before = window.table.rowCount()
    window._handle_files_dropped([str(p.work / 'inlet_own.grim')])
    p.pump(lambda: window.table.rowCount() == before + 1 and idle(), what='loading')
    # Phase Center asks in the axes of the file: x toward its azimuth 0, here the nose (+y of the vehicle), y toward azimuth 90, here the left side.
    move('inlet_own', -np.array((PLACE[1], -PLACE[0], PLACE[2])) / INCH, 'inlet_fixed.grim')
    assembly()
    start_vehicle()
    panel.add_piece(str(p.work / 'inlet_fixed.grim'))
    settle()
    print('    next:', panel.next_step_label.text())
    want = np.stack([seen(looks(AZ, EL), g, at=PLACE) for g in GHZ], 2)
    try:
        right('a part in place that Phase Center moved to the body\'s origin', build('inlet.grim') - BODY, want, 1e-3)
        print('    said:', said_about_moves())
    except Exception as error:
        print('    inlet:', type(error).__name__, str(error)[:300])

with p.step('a groove from GHOST, drawn away from its origin'):
    GROOVE_GHZ = np.array([2., 3.])
    RcsGrid(AZ, EL, GROOVE_GHZ, list(POLS), rcs=point_targets(AZ, EL, GROOVE_GHZ, POLS), units=SIGMA_3D).save(p.work / 'body.grim')
    tabs.setCurrentIndex(0)
    before = window.table.rowCount()
    window._handle_files_dropped([str(p.work / f'{n}.grim') for n in ('off_with', 'off_without')])
    p.pump(lambda: window.table.rowCount() == before + 2 and idle(), what='loading')
    inches = np.array((.02, .03, 0)) / INCH
    difference = press(window.btn_coherent_sub, 'off_with', 'off_without')
    move(difference, inches, 'groove_fixed.grim')
    move('off_with', inches, 'off_with_moved.grim')
    move('off_without', inches, 'off_without_moved.grim')
    assembly()
    fields_ = {}
    for name, response, without in (('groove', 'groove.grim', None), ('fixed', 'groove_fixed.grim', None), ('pair', 'with.grim', 'without.grim'),
                                    ('whole moved', 'off_with_moved.grim', None), ('both moved', 'off_with_moved.grim', 'off_without_moved.grim'),
                                    ('one drawn at the origin, one moved there', 'with.grim', 'off_without_moved.grim'),
                                    ('the move of one forgotten', 'off_with.grim', 'off_without_moved.grim')):
        start_vehicle()
        (p.work / 'joint.csv').write_text('x,y,z\n' + ''.join(','.join(repr(float(v)) for v in np.divide(at, INCH)) + '\n' for at in JOINT))
        told = []

        def answer(dialog):
            dialog.csv.set_path(str(p.work / 'joint.csv')), dialog.csv.editing_finished.emit()
            dialog.pickers['response'].set_path(str(p.work / response)), dialog.pickers['response'].editing_finished.emit()
            asked = dialog.form.isRowVisible(dialog.pickers['without_gap'])
            if without:
                dialog.pickers['without_gap'].set_path(str(p.work / without)), dialog.pickers['without_gap'].editing_finished.emit()
            dialog.name_edit.setText('joint')
            dialog.accept()
            told.append(dialog.problem.text())
            if response != 'groove.grim' and response != 'groove_fixed.grim':
                verdict(f'{name}: the window asks for the solution without the gap', asked)
            return dialog.result()

        p.on_dialog['LineDialog'] = answer
        panel.add_part_actions['line'].trigger()
        settle()
        print(f'  {name}:', *told, '| next:', panel.next_step_label.text()[:160])
        # Only one of the two files moved, or the whole solution alone: the line is refused, and the body stays alone.
        taken = 'saves the body alone' not in panel.next_step_label.text()
        verdict(f'{name}: ' + ('added' if taken else 'refused'), taken == (name in ('groove', 'fixed', 'pair', 'both moved')))
        if not taken:
            continue
        try:
            fields_[name] = build(f'line_{name}.grim'.replace(' ', '_')) - field('body.grim')
        except Exception as error:
            print('    ', type(error).__name__, str(error)[:300])
            continue
        off = np.abs(fields_[name] - fields_['groove']).max() / np.abs(fields_['groove']).max()
        verdict(name, off < 1e-3, f'off by {off:.1e} of the peak of the groove; says: ' + str([line[:170] for line in advice().splitlines() if 'Phase Center' in line or 'whole' in line]))

with p.step('bodies that were moved'):
    body_file('body.grim', **GHOST_FIELD)
    BODY = field('body.grim')
    tabs.setCurrentIndex(0)
    before = window.table.rowCount()
    window._handle_files_dropped([str(p.work / 'body.grim')])
    p.pump(lambda: window.table.rowCount() == before + 1 and idle(), what='loading')
    SHIFT = np.array((2., 1., -.5))                         # inches, in the axes of the vehicle
    made_body = move('body', (SHIFT[1], -SHIFT[0], SHIFT[2]), 'body_moved.grim')
    moved_mesh = deck_body() - SHIFT * INCH
    write_stl('body_moved.stl', moved_mesh)
    # What the tab says are the numbers typed into Phase Center, in the axes of the file: (1, -2, -0.5). Taken as the axes of the mesh:
    LITERAL = np.array((SHIFT[1], -SHIFT[0], SHIFT[2]))
    write_stl('body_literal.stl', deck_body() - LITERAL * INCH)
    assembly()
    for mesh, by in (('body.stl', 0 * SHIFT), ('body_moved.stl', SHIFT), ('body_literal.stl', LITERAL)):
        places = [(np.array(at) - by * INCH, normal, angle) for at, normal, angle in DECK]
        panel.clear_all()
        settle()
        browse(panel.base_picker, 'body_moved.grim')
        browse(panel.surface_picker, mesh)
        choose(panel.surface_units, 'meters'), choose(panel.coordinate_units, 'inches')
        print('window:', add_copies('latch', 'latch_fixed.grim', rows(places), 'x,y,z,angle'), '| next:', panel.next_step_label.text())
        added = build(f"vehicle_{mesh.split('.')[0]}.grim") - field('body_moved.grim')
        # What the parts add on the vehicle about its old origin, seen from the new one.
        d = looks(AZ, EL)[0]
        about = np.stack([np.exp(-2j * wavenumber(g) * (d @ (SHIFT * INCH))) for g in GHZ], 2)[..., None]
        want = truth(of(DECK), behind_block) * about
        off = np.abs(added - want).max() / np.abs(want).max()
        about_body = [line for line in said_about_moves() if 'body_moved.grim' in line]
        if by is SHIFT:
            right('moved body with a mesh and a CSV about the same new origin', added, want, 1e-3)
            verdict('the message about the body has the move in the axes of the mesh', '(2, 1, -0.5)' in str(about_body), about_body)
            verdict('the body is not said to lack what Phase Center took out', 'amplitude convention' not in advice())
        else:
            print(f'    moved body with {mesh}: off by {off:.1e} of the peak')
    print('    the saved vehicle about its origin:', str(np.load(p.work / 'vehicle_body_moved.grim')['phase_reference'])[-70:])
    tabs.setCurrentIndex(0)
    parts = field('vehicle_body_moved.grim') - field('body_moved.grim')
    for other in (made_body, 'body'):
        made = press(window.btn_coherent_sub, 'vehicle_body_moved', other)
        got = window.table.item(row_of(made), 0).data(Qt.UserRole).rcs / np.sqrt(4 * np.pi)
        print(f'    in Plotting, vehicle less {other!r}: off by {np.abs(got - parts).max() / np.abs(parts).max():.1e} of the parts; status bar:', window.status.currentMessage()[:260])

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print('dialogs:', [str(each)[:300] for each in p.dialogs[-6:]])
print('all in', round(time.time() - began, 1), 's')
sys.stdout.flush()
from probe_kit import leave
leave(0)
