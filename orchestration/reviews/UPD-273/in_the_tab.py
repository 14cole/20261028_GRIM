"""UPD-273: a fastener from GHOST's run "Fastener in a flat skin" on a rocket, through Assembly's window, a script, and a saved vehicle.

    PYTHONPATH=orchestration/checks python in_the_tab.py CHECKOUT OUT FILES         FILES: the folder with the rocket, as for UPD-186/vehicle_files.py

What does the window say, and is the build the same from a script, from the saved and reopened vehicle, and with the file's record of the skin taken out as before the update?
"""
import inspect
import sys
from pathlib import Path

sys.argv[4:] = ['none']
HERE_273 = Path(__file__).resolve().parent
__file__ = str(HERE_273.parent / 'UPD-186' / 'vehicle_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nBox_186.question, ')[0], __file__, 'exec'), globals())
Box_186.question, Box_186.warning = answer_186('question'), answer_186('warning')
sys.path.insert(0, str(HERE_273.parent / 'UPD-264'))
from exact import half_sphere                                    # noqa: E402
from ghost_backend.assembly.fields import save_fastener_grim     # noqa: E402
from GRIM_Backend.assembly.headless import Vehicle                # noqa: E402

takes = 'skin_impedances' in inspect.signature(save_fastener_grim).parameters
place = rocket_170('fastener')
GHZ = [float(f) for f in RcsGrid.load(str(place / 'rocket.grim')).frequencies]
aspects = np.arange(0., 91., 1.)


def write_273(name, zeta=None):
    body = {f: dict(theta_deg=aspects, amp_vv=v, amp_hh=h) for f in GHZ for v, h in [half_sphere(.004, [], f, aspects)[:2]]}
    save_fastener_grim(body, str(place / name), **(dict(skin_impedances={f: [[zeta, zeta]] * 10 for f in GHZ}) if takes and zeta is not None else {}))


write_273('bolt.grim', 0.), write_273('plain.grim'), write_273('coated.grim', .3 + .2j)
points = (place / 'latches.csv').read_text(encoding='utf-8').splitlines()[:3]
for name in ('bolt', 'plain', 'coated'): (place / f'{name}.csv').write_text('\n'.join(points) + '\n', encoding='utf-8')
fields_273, field = {}, lambda name: np.asarray(RcsGrid.load(str(place / name)).rcs)


def largest(a, b): return float(np.abs(a - b).max() / np.abs(b).max())


def notes_273():
    s = panel.record_notes_section
    return panel.record_notes_label.text() if not s.isHidden() else ''


panel.clear_all(); settle(); drop([place / 'rocket.grim', place / 'rocket.stl']); settle(); wait_160()                    # the rocket alone, without its own parts
choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches'); settle()
print('    left:', [(part.name, part.kind) for part in panel.vehicle_parts()], '| shadow', panel.shadow.isChecked(), '| flip normals', panel.flip_normals.isChecked())
bare, line = result_170(place, 'without.grim'); say(bare is not None, f'the rocket alone is built: {line}')
for name in ('bolt', 'plain', 'coated'):
    drop([place / f'{name}.grim', place / f'{name}.csv']); settle(); wait_160()
    part = next((x for x in panel.vehicle_parts() if x.kind == 'point'), None); say(part is not None, f'{name}: one 3-D part in the list')
    built, line = result_170(place, f'with_{name}.grim'); say(built is not None, f'{name}: built, {line}')
    noted = notes_273(); curved = 'Corrected for the curve of the skin' in noted
    say(curved == (takes and name != 'plain'), f'{name}: the notes for the record say {noted!r}; to check: {panel.validation_warning_label.text() if not panel.validation_warning_label.isHidden() else ""!r}; bar {panel.next_step_label.text()!r}')
    fields_273[name] = field(f'with_{name}.grim')
    vehicle = Vehicle(place / 'rocket.grim', place / 'rocket.stl', units='inches', mesh_units=panel.surface_units.currentText().split(' (')[0]); vehicle.add_3d_part(place / f'{name}.grim', place / f'{name}.csv')
    by_script = field(Path(vehicle.build(place / f'script_{name}.grim').output_path).name); say(largest(by_script, fields_273[name]) < 1e-6, f'{name}: a script builds the same, to {largest(by_script, fields_273[name]):.1e}')
    menu_186(panel.save_vehicle_as_action, place / f'{name}_vehicle.json'); saved = there_186(place)
    menu_186(panel.new_vehicle_action, answers=('Discard', 'Yes')); say(not [x for x in panel.vehicle_parts() if x.kind == 'point'], f'{name}: a new vehicle is empty')
    menu_186(panel.open_vehicle_action, next(place / n for n in saved if n.startswith(f'{name}_vehicle'))); say(any(x.kind == 'point' for x in panel.vehicle_parts()), f'{name}: opened again, {told_186()["title"]!r}')
    again, line = result_170(place, f'again_{name}.grim'); say(again is not None and largest(field(f'again_{name}.grim'), fields_273[name]) < 1e-9, f'{name}: opened again it builds the same: {line}')
    say(('Corrected for the curve of the skin' in notes_273()) == curved, f'{name}: with the same note')
    panel.remove_vehicle_feature('point', next(x.name for x in panel.vehicle_parts() if x.kind == 'point')); settle(); wait_160()
alone = {name: values - field('without.grim') for name, values in fields_273.items()}
for name in ('bolt', 'coated'):
    d = 20 * np.log10(np.maximum(np.abs(alone[name]), 1e-12) / np.maximum(np.abs(alone['plain']), 1e-12)); on = np.abs(alone['plain']) > .1 * np.abs(alone['plain']).max()
    print(f'    {name} against the file without the record: {d[on].min():+.1f} to {d[on].max():+.1f} dB, at looks within 20 dB of its strongest')
print('===', 'done')
leave(1 if 'found' in globals() and found else 0)
