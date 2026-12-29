"""changed_since.py CHECKOUT OUT FILES [PART ...]: does Results say when the vehicle has changed since the build, and only then?

    PYTHONPATH=orchestration/checks python changed_since.py CHECKOUT OUT FILES [changes disk rest times]        FILES: the folder with the rocket

changes   every setting that changes the result, changed and taken back; and what doesn't change it: eyes, folders, names, the view, saving
disk      the files of the vehicle replaced on disk by others, touched only, deleted, and put back
rest      New, Open, a canceled build, a build that fails, the same vehicle opened again, a build after a change
times     how long a click takes with a vehicle of 2,000 points"""
import os
import sys
import time
from pathlib import Path
mine_c = sys.argv[4:] or ['changes', 'disk', 'rest']; sys.argv[4:] = ['none']
HERE_C = Path(__file__).resolve().parents[1]
__file__ = str(HERE_C / 'UPD-186' / 'vehicle_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nBox_186.question, ')[0], __file__, 'exec'), globals())
from PySide6.QtWidgets import QLabel as Label_c, QWidget as Widget_c
from GRIM_Backend.datasets.grid import RcsGrid as Grid_c
results_c = window.assembly_workspace.response_comparison; wrong_c = []


def line_c():
    settle(); p.pump()
    if window.main_tabs.currentWidget() is not window.assembly_workspace: window.main_tabs.setCurrentWidget(window.assembly_workspace)
    tabs = window.assembly_workspace.viewer_tabs; before = tabs.currentIndex(); tabs.setCurrentWidget(results_c); p.pump()
    said = [' '.join(each.text().split()) for each in results_c.findChildren(Label_c) if each.isVisible() and re.search('chang|since|outdated|earlier', each.text(), re.I)]
    tabs.setCurrentIndex(before); p.pump()
    return ' / '.join(said)


def should_c(want, what):
    said = line_c(); ok = bool(said) == want if want is not None else True
    print(f'    {"" if ok else "WRONG "}{what:66s} {said or "-"}', flush=True)
    if not ok: wrong_c.append(what)


def there_and_back_c(what, do, undo, want=True):
    try:
        do(); wait_160(); should_c(want, what); undo(); wait_160(); should_c(False, '   taken back')
    except Exception as error:
        print(f'    WRONG {what}: {type(error).__name__}: {str(error)[:150]}'); wrong_c.append(what)


def changed_grid_c(path, times=1.3):
    grid = Grid_c.load(str(path)); grid = Grid_c(grid.azimuths, grid.elevations, grid.frequencies, grid.polarizations, rcs=np.asarray(grid.rcs)*times, units=dict(grid.units)); path.unlink(); grid.save(str(path))


def changes_c():
    place = example_vehicle('changes'); should_c(False, 'before any build'); print('    built', build_186(), told_186()['bar']); should_c(False, 'right after the build')
    names = [part.name for part in panel.vehicle_parts()]; print('    parts', names)
    for name in names: there_and_back_c(f'{name} off', lambda: check_part(name, False), lambda: check_part(name, True))
    for label, box in (('shadowing', panel.shadow), ('flip mesh normals', panel.flip_normals)): there_and_back_c(label, lambda: box.click(), lambda: box.click())
    there_and_back_c('units of the points', lambda: choose(panel.coordinate_units, 'meters'), lambda: choose(panel.coordinate_units, 'inches'))
    there_and_back_c('units of the mesh', lambda: choose(panel.surface_units, 'meters'), lambda: choose(panel.surface_units, 'inches'))
    other = place / 'other body.grim'; shutil_186.copy(place / 'rocket.grim', other); changed_grid_c(other); first = panel.base_picker.path()
    there_and_back_c('another body', lambda: panel.base_picker.set_path(str(other)), lambda: panel.base_picker.set_path(first))
    print('    what does not change the result:')
    there_and_back_c('the camera and the 3-D view', lambda: window.assembly_workspace.viewer_tabs.setCurrentIndex(0), lambda: None, want=False)
    there_and_back_c('an eye closed', lambda: panel.parts_table.cellWidget(0, 5).click(), lambda: panel.parts_table.cellWidget(0, 5).click(), want=False)
    there_and_back_c('show mesh normals', lambda: panel.mesh_normals.click(), lambda: panel.mesh_normals.click(), want=False)
    menu_186(panel.save_vehicle_action); should_c(False, 'saved'); menu_186(panel.save_vehicle_as_action, place / 'elsewhere'); should_c(False, 'saved under another name'); print('   ', told_186())
    check_part(names[-1], False); should_c(True, 'changed again'); print('    built', build_186()); should_c(False, 'after a new build')


def disk_c():
    place = example_vehicle('disk'); print('    built', build_186()); should_c(False, 'right after the build')
    for name in ('rocket.grim', 'fastener.grim', 'seam.grim', 'fastener.csv', 'seam.csv', 'rocket.stl'):
        path = place / name; first, stamp = path.read_bytes(), path.stat()
        def replaced():
            if name.endswith('.grim'): changed_grid_c(path)
            elif name.endswith('.csv'): text = path.read_text().splitlines(); path.write_text('\n'.join(text[:-1])+'\n')
            else: path.write_bytes(first[:-1] + bytes([first[-1] ^ 1]) if len(first) % 2 else first + b' ')
        def back(): path.write_bytes(first); os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        there_and_back_c(f'{name} replaced on disk', replaced, back)
    path = place / 'rocket.grim'; stamp = path.stat(); os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 5_000_000_000)); should_c(None, 'rocket.grim touched only (same contents)'); os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns)); should_c(False, '   the old time again')
    kept = path.read_bytes(); path.unlink(); should_c(None, 'rocket.grim deleted'); path.write_bytes(kept); os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns)); should_c(False, '   put back')


def rest_c():
    place = example_vehicle('rest'); print('    built', build_186(), told_186()); menu_186(panel.save_vehicle_action); vehicle = next(place.glob('*.assembly.json')); names = [part.name for part in panel.vehicle_parts()]
    menu_186(panel.new_vehicle_action, answers=['Save']); should_c(False, 'File > New'); panel.load_recipe_path(vehicle); wait_160(); should_c(False, 'the vehicle opened again')
    check_part(names[-1], False); should_c(None, '   and changed there, without a build in this window'); check_part(names[-1], True)
    print('    built', build_186()); should_c(False, 'built again'); check_part(names[0], False); should_c(True, 'changed')
    panel.build_button.click(); p.pump(); panel.cancel_operation_button.click(); wait_160(); print('    canceled:', told_186()['below'][:90]); should_c(None, 'after a canceled build')
    menu_186(panel.new_vehicle_action, answers=['Discard']); should_c(False, 'New after a change'); place = example_vehicle('second'); should_c(False, 'another vehicle, not built')
    print('    built', build_186()); (place / 'seam.grim').unlink(); check_part([part.name for part in panel.vehicle_parts()][0], False); print('    a part of it is gone:', build_186(), told_186()['bar'][:100]); should_c(True, 'changed, and the new build could not run')


def times_c():
    place = example_vehicle('times'); lines = (place / 'fastener.csv').read_text().splitlines(); print('    head', lines[:2])
    (place / 'fastener.csv').write_text('\n'.join([lines[0], *[lines[1 + i % (len(lines) - 1)] for i in range(2000)]]) + '\n'); panel.clear_all(); settle(); quiet_154(drop, [f'times/{name}' for name in EXAMPLE]); choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
    print('    built', build_186(), told_186()['bar'][:80]); names = [part.name for part in panel.vehicle_parts()]
    for label, act in ((f'{names[-1]} off and on', lambda: (box_of(names[-1]).setCheckState(Qt.CheckState.Unchecked), p.pump(), box_of(names[-1]).setCheckState(Qt.CheckState.Checked), p.pump())), ('shadowing off and on', lambda: (panel.shadow.click(), p.pump(), panel.shadow.click(), p.pump())),
                       ('Results shown and left ten times', lambda: [(window.assembly_workspace.viewer_tabs.setCurrentIndex(i % 2 and window.assembly_workspace.viewer_tabs.indexOf(results_c)), p.pump()) for i in range(20)])):
        took = []
        for _ in range(5): start = time.perf_counter(); act(); took.append(time.perf_counter() - start)
        print(f'    {label:44s} {sorted(took)[2]*1e3:8.1f} ms')


for part_c in mine_c:
    print(f'--- {part_c}'); globals()[part_c + '_c']()
print('===', len(wrong_c), 'wrong', wrong_c); panel._recipe_dirty = False
[print('PROBLEM', each) for each in p.problems[:5]]; from probe_kit import leave as leave_c; leave_c(bool(wrong_c))
