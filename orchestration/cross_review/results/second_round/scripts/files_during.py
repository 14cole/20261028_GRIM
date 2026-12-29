"""While GRIM checks and builds: files dropped, boxes and settings clicked, Save, Save as, New, Open, another result name, a CSV or a response saved again. Afterwards: does the saved
result hold what the saved vehicle (.assembly.json beside it) says, and does the list show what is in the model?"""
from files_kit import *
import files_kit as kit, random
from GRIM_Backend.assembly.headless import run_recipe
panel, space = assembly(); kit.panel, kit.space = panel, space
seed, count = int(sys.argv[3]), int(sys.argv[4]); rnd = random.Random(seed); bad = 0
place = vehicle('ex'); shutil.copy(place / 'fastener.grim', place / 'latch.grim'); (place / 'latch.csv').write_text('name,x,y,z\nlatch,3.0,4.0,0.0\n')
versions = {}
for k, factor in enumerate((1.0, 4.0)):
    with np.load(EX / 'fastener.grim', allow_pickle=False) as a: c = {n: a[n] for n in a.files}
    c['rcs_complex'] = (c['rcs_complex'] * factor).astype(c['rcs_complex'].dtype); f = D / f'version{k}.grim'
    with open(f, 'wb') as out: np.savez_compressed(out, **c)
    versions[k] = f.read_bytes()
def quiet(): p.pump(lambda: not panel.job_is_running(), 60); settle()
def act():
    what = rnd.choice(['drop', 'box', 'flip', 'save', 'save as', 'new', 'open', 'name', 'response saved', 'csv saved', 'remove', 'units', 'mirror'])
    if what == 'drop':
        use([place / 'latch.grim', place / 'latch.csv'])
    elif what == 'box':
        n = rnd.choice(['seam', 'Fastener']); row = next((r for r, s in enumerate(panel._shown_rows or ()) if s[0].name == n), None)
        if row is not None: it = panel.parts_table.item(row, 0); it.setCheckState(Qt.CheckState.Unchecked if it.checkState() == Qt.CheckState.Checked else Qt.CheckState.Checked)
    elif what == 'flip': b = panel.vehicle_feature_controls['line']['flip']; b.isEnabled() and b.isVisibleTo(panel) and b.click()
    elif what == 'mirror': b = panel.vehicle_feature_controls['point']['mirror'].box; b.isEnabled() and b.isVisibleTo(panel) and b.click()
    elif what == 'save': panel.save_vehicle_action.isEnabled() and menu(panel.save_vehicle_action)
    elif what == 'save as': panel.save_vehicle_as_action.isEnabled() and menu(panel.save_vehicle_as_action, place / f'other{rnd.randint(1, 3)}.assembly.json', given=['Yes'])
    elif what == 'new': panel.new_vehicle_action.isEnabled() and menu(panel.new_vehicle_action, given=['Cancel'])
    elif what == 'open': 
        try: panel._load_recipe_file(str(place / 'rocket_vehicle.assembly.json')) if (place / 'rocket_vehicle.assembly.json').exists() else None
        except Exception as exc: print('      open:', str(exc)[:100])
    elif what == 'name' and panel.output_picker.isEnabled(): panel.output_picker.set_path(str(place / rnd.choice(['rocket_vehicle.grim', 'second.grim']))); panel._output_path_changed()
    elif what == 'response saved': (place / 'fastener.grim').write_bytes(versions[rnd.randint(0, 1)])
    elif what == 'csv saved': (place / 'fastener.csv').write_text('name,x,y,z\n' + ''.join(f'bolt {j},3.0,{y},0.0\n' for j, y in enumerate(rnd.sample(range(-10, 12), rnd.randint(2, 6)))))
    elif what == 'remove': panel.remove_part_button.isEnabled() and panel.remove_part_button.isVisibleTo(panel) and rnd.random() < .3 and panel.remove_part_button.click()
    elif what == 'units' and panel.coordinate_units.isEnabled(): pass
    return what
builds = refused = 0
for k in range(count):
    if time.time() - p.started > 85: print('time is up at', k); break
    clear(); answers[:] = ['Yes'] * 6
    if not panel.vehicle_parts() or len(panel.vehicle_parts()) < 2: menu(panel.new_vehicle_action, given=['Discard']); use([place / n for n in ('rocket.stl', 'rocket.grim', 'fastener.grim', 'fastener.csv', 'seam.grim', 'seam.csv')]); inches()
    if panel.next_step_action.isVisibleTo(panel) and not panel.build_button.isEnabled(): panel.next_step_action.click(); settle()
    for n in ('Fastener', 'Latch', 'seam'):
        if any(q.name == n for q in panel.vehicle_parts()) and rnd.random() < .3: panel.show_part('line' if n == 'seam' else 'point', n)
    out = pathlib.Path(panel.output_picker.path()); before = sha(out) if out.exists() else None
    if not panel.build_button.isEnabled(): refused += 1; print(k, 'not enabled:', told()['bar'][:120], '|', told()['below'][:120]); [panel.use_points(kind, name, panel.points_source(kind, name)) for kind, name in panel.changed_sources()]; settle(); continue
    panel.build_button.click(); did = []
    for _ in range(rnd.randint(1, 4)):
        end = time.time() + rnd.random() * .25
        while time.time() < end: QApplication.processEvents(); time.sleep(.002)
        busy = panel.job_is_running(); did.append((act(), busy, panel._active_kind))
    quiet(); state = told()
    # the result and the vehicle beside it: build the saved vehicle again without a window, in a folder of its own
    where = out if out.suffix == '.grim' else pathlib.Path(str(out) + '.grim'); now = sha(where) if where.exists() else None
    text = f'{k} {[d[0] + (":" + d[2] if d[1] else "") for d in did]} -> {state["title"]} | {state["bar"][:70]} | {state["below"][:90]}'
    if now != before and 'Done' in state['bar']:
        builds += 1; vehicle_file = panel._recipe_path; values = json.loads(pathlib.Path(vehicle_file).read_text())
        same_files = not any(d[0] in ('response saved', 'csv saved') for d in did)
        twin = D / f'twin{k}'; menu(panel.save_copy_action, twin); quiet(); f = next(twin.glob('*.assembly.json'), None)
        if same_files and f:
            j = json.loads(f.read_text()); held = twin / where.name; held.exists() and held.unlink(); [q.unlink() for q in twin.glob('*_parts.grim')]
            try: run_recipe(f); d = differ(rcs(where), rcs(held)) if held.exists() else 'not built'
            except Exception as exc: d = str(exc)[:200]
            text += f' | against its vehicle built again: {d}'
            if not isinstance(d, dict) or d['rel'] > 1e-6: bad += 1; text = '   WRONG ' + text
    print(text[:420])
    listed = {q.name: q.used for q in panel.vehicle_parts() if q.kind != 'body'}; boxes = {s[0].name: panel.parts_table.item(r, 0).checkState() for r, s in enumerate(panel._shown_rows or ()) if s[0].kind != 'body' and s[0].kind != 'folder'}
    for n, u in listed.items():
        if n in boxes and {2: Qt.CheckState.Checked, 1: Qt.CheckState.PartiallyChecked, 0: Qt.CheckState.Unchecked}[u] != boxes[n]: bad += 1; print('   WRONG box of', n, u, boxes[n])
    if p.dialogs: p.dialogs.clear()
print('seed', seed, 'WRONG', bad, 'builds', builds, 'refused', refused, round(time.time() - p.started), 's')
done()
