"""Single copies and lines are left out (Choose which…). Then random steps: rows of the CSV in another order, other names, no names, units changed, saved and opened, copied,
other parts added and removed, mirror. The places that are left out must stay the ones I left out; what is built must be a build of the rest."""
from files_kit import *
import files_kit as kit, random, csv as csv_
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.assembly.model import _resolved_user_path
panel, space = assembly(); kit.panel, kit.space = panel, space
seed, count = int(sys.argv[3]), int(sys.argv[4]); rnd = random.Random(seed); bad = 0
place = vehicle('ex')
rows = [l.split(',') for l in (place / 'fastener.csv').read_text().splitlines()][1:]
points = [(r[0], tuple(map(float, r[1:4]))) for r in rows]            # name, place
out = set(); mirror = False; extra = None; settings_flip = False
def write(order=None, names=True):
    rows_ = list(points)
    if order: rnd.shuffle(rows_)
    kind = rnd.choice(['names', 'same names', 'none']) if names else 'names'
    head = 'x,y,z' if kind == 'none' else 'name,x,y,z'
    text = [head] + [','.join(([] if kind == 'none' else [n if kind == 'names' else 'bolt']) + [repr(v) for v in at]) for n, at in rows_]
    time.sleep(.012); (place / 'fastener.csv').write_text('\n'.join(text) + '\n'); return kind
def now_out():
    v = panel.model.values; path = _resolved_user_path(v.point_locations_csv, base_dir=v.base_dir)
    held = [r for r in csv_.reader(open(path))][1:]; ids = {r[0]: tuple(round(float(x), 3) for x in r[2:5]) for r in held if r[1] == 'Fastener'}
    return {at for i, at in ids.items() if i in v.excluded_point_placement_ids}, len(ids), [i for i in v.excluded_point_placement_ids if i not in {r[0] for r in held}]
def check(step):
    global bad
    got, n, dead = now_out(); want = {tuple(round(x, 3) for x in at) for at in out}
    if got != want or n != len(points): bad += 1; print('   WRONG', step, 'left out', sorted(got), 'for', sorted(want), 'of', n)
    if dead: print('   note: left-out names without a row', dead)
def toggle(at, on):
    v = panel.model.values; path = _resolved_user_path(v.point_locations_csv, base_dir=v.base_dir)
    i = next(r[0] for r in [r for r in csv_.reader(open(path))][1:] if r[1] == 'Fastener' and all(abs(float(a) - b) < 1e-3 for a, b in zip(r[2:5], at)))
    panel.show_part('point', 'Fastener'); panel._choose_single_placements(); p.pump(); tree = panel.spatial_feature_tree
    tree._instance_items[('point', i)].setCheckState(2, Qt.CheckState.Checked if on else Qt.CheckState.Unchecked); settle()
for k in range(count):
    step = rnd.choice(['toggle'] * 4 + ['csv'] * 4 + ['units', 'save open', 'save open', 'extra', 'mirror', 'move one', 'rename', 'build', 'copy'])
    note = ''
    if step == 'toggle':
        at = rnd.choice(points)[1]
        if at in out: out.discard(at); toggle(at, True)
        elif len(out) < len(points) - 2: out.add(at); toggle(at, False)
        note = at, at in out
    elif step == 'csv': note = write(order=True); use([place / 'fastener.csv'])
    elif step == 'units':
        for u in ('meters', 'inches'): panel.coordinate_units.setCurrentIndex(panel.coordinate_units.findData(u)); settle()
    elif step == 'save open': menu(panel.save_vehicle_as_action, place / f'v{k}.assembly.json', given=['Yes']); f = panel._recipe_path; menu(panel.new_vehicle_action); panel._load_recipe_file(str(f)); settle()
    elif step == 'extra':
        if extra is None:
            shutil.copy(place / 'fastener.grim', place / 'latch.grim'); (place / 'latch.csv').write_text('name,x,y,z\n' + ''.join(f'{n},{x},{y + .7},{z}\n' for n, (x, y, z) in points[:3])); had = {q.name for q in panel.vehicle_parts()}
            use([place / 'latch.grim', place / 'latch.csv']); extra = next(q.name for q in panel.vehicle_parts() if q.name not in had); note = 'added', extra
        else: panel.show_part('point', extra); panel.remove_part_button.click(); settle(); note = 'removed', extra; extra = None
    elif step == 'mirror': mirror = not mirror; panel._select(('point', 'Fastener')) if False else panel.show_part('point', 'Fastener'); p.pump(); panel.vehicle_feature_controls['point']['mirror'].box.click(); settle()
    elif step == 'move one':
        inside = [q for q in points if q[1] not in out]
        if not inside: continue
        q = rnd.choice(inside); at = (q[1][0], round(q[1][1] - rnd.uniform(.5, 2), 3), q[1][2])
        if at[1] < -14: continue
        points[points.index(q)] = (q[0], at); write(order=False, names=False); use([place / 'fastener.csv']); note = q[0]
    elif step == 'copy':
        menu(panel.save_vehicle_as_action, place / f'w{k}.assembly.json', given=['Yes']); mine_file = panel._recipe_path; menu(panel.save_copy_action, D / f'copy {k}'); f = next((D / f'copy {k}').glob('*.assembly.json'))
        menu(panel.new_vehicle_action, given=['Discard']); panel._load_recipe_file(str(f)); settle(); check(f'{k} in the copy'); menu(panel.new_vehicle_action, given=['Discard']); panel._load_recipe_file(str(mine_file)); settle()
    elif step == 'build':
        if not panel.build_button.isEnabled(): print(k, 'not enabled', told()['bar']); continue
        ok = build('Yes')
        if not pathlib.Path(panel.output_picker.path()).exists() or 'Done' not in told()['bar']: v_ = panel.model.values; print('   rows', [(r[0], r[1], r[2:5]) for r in list(csv_.reader(open(_resolved_user_path(v_.point_locations_csv, base_dir=v_.base_dir))))[1:]], 'left out', sorted(v_.excluded_point_placement_ids), 'latch.csv', (place / 'latch.csv').read_text().split() if (place / 'latch.csv').exists() else None, 'mirror', {n: q.get('mirror') for n, q in v_.point_response_settings.items()}); print(k, 'NOT BUILT', ok, told()['below'], 'points', [q[1] for q in points if q[1] not in out], 'mirror', panel.model.values.point_response_settings.get('Fastener')); continue
        got = rcs(panel.output_picker.path())
        v = Vehicle(EX / 'rocket.grim', EX / 'rocket.stl', units='inches'); mine_ = D / 'mine.csv'; m = panel.model.values.point_response_settings.get('Fastener', {}).get('mirror', False); used = [at for _n, at in points if at not in out]
        if m: near = lambda a, b: all(abs(u - v) < 1e-3 for u, v in zip(a, b)); used += [i for i in [(-x, y, z) for x, y, z in used] if not any(near(i, at) for _n, at in points)]; m = False
        mine_.write_text('name,x,y,z\n' + ''.join(f'p{j},{x},{y},{z}\n' for j, (x, y, z) in enumerate(used)))
        v.add_3d_part(EX / 'fastener.grim', mine_, name='Fastener', mirror=m); v.add_line(EX / 'seam.grim', EX / 'seam.csv', name='seam')
        if extra: v.add_3d_part(place / 'latch.grim', place / 'latch.csv', name='latch')
        try: v.build(D / 'mine.grim'); d = differ(got, rcs(D / 'mine.grim')); note = d
        except Exception as exc: d = str(exc)[:200]; note = d
        if not isinstance(d, dict) or d['rel'] > 1e-5: bad += 1; v_ = panel.model.values; print('   WRONG build', d, 'rows', [(r[0], r[1], r[2:]) for r in list(csv_.reader(open(_resolved_user_path(v_.point_locations_csv, base_dir=v_.base_dir))))[1:]], 'left out', sorted(v_.excluded_point_placement_ids), 'mirror', v_.point_response_settings, '\n   MY rows', list(csv_.reader(open(_resolved_user_path(v.values.point_locations_csv, base_dir=v.values.base_dir)))), v.values.point_response_settings, 'latch', extra and (place / 'latch.csv').read_text(), 'lines', v_.line_response_settings, v.values.line_response_settings)
    print(f'{k} {step}: {note}'[:160]); check(f'{k} {step}')
    if p.dialogs: print('   dialogs', p.dialogs[:2]); p.dialogs.clear()
print('seed', seed, 'WRONG', bad, 'left out in the end', len(out), round(time.time() - p.started), 's')
done()
