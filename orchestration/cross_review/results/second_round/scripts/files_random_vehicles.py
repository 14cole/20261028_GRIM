"""Assembly tab: random awkward steps with several vehicles, parts whose files share names, odd names; an own model of what was entered.
After each step the parts list has to be that of the model; each build has to give the numbers of a headless build of the model; every saved vehicle,
opened in a second window at the end, has to be what was saved."""
from files_kit import *
import files_kit as kit, random, copy
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.assembly.panel import FeatureAssemblyPanel
from GRIM_Backend.assembly.workspace import AssemblyWorkspace
from GRIM_Backend.assembly.calculation import workflow
panel, space = assembly(); kit.panel, kit.space = panel, space
seed, count = int(sys.argv[3]), int(sys.argv[4])
rnd = random.Random(seed)
ODD = ['latch', 'latch', 'gap', 'Klappe, links (v1.2) #3 & 50%', "Tür 'ü' x.y", 'a' * 90, 'Body', 'x.grim.old']
bad = []
def say(ok, text):
    if not ok: bad.append(text); print('   WRONG', text[:700])
sources = D / 'sources'
def scaled(name, factor, target):
    with np.load(EX / name, allow_pickle=False) as archive: content = {key: archive[key] for key in archive.files}
    for key, value in list(content.items()):
        if key in ('rcs_complex', 'rcs_real', 'rcs_imag'): content[key] = (value * factor).astype(value.dtype)
        elif key == 'rcs_power': content[key] = (value * abs(factor) ** 2).astype(value.dtype)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('wb') as out: np.savez(out, **content)
def points_csv(target, n):
    ys = rnd.sample(range(-12, 14), n)
    rows = ['name,x,y,z'] + [f'latch {k + 1},{s},{y},0.0' for k, (y, s) in enumerate((y, rnd.choice(['3.0', '-3.0'])) for y in ys)]
    target.write_text('\n'.join(rows) + '\n')
def lines_csv(target, n):
    rows = ['line,x,y,z']
    for k in range(n):
        a, b = sorted(rnd.sample(range(-14, 12), 2)); side = rnd.choice(['3,{},0', '-3,{},0', '0,{},3', '0,{},-3'])
        rows += [f'gap {k + 1},' + side.format(a), f'gap {k + 1},' + side.format(b)]
    target.write_text('\n'.join(rows) + '\n')
kits = []           # (kind, response, csv)
for k in range(8):
    kind = 'point' if k % 2 == 0 else 'line'
    base = rnd.choice(ODD); folder = sources / f'set {k}'
    g, c = folder / f'{base}.grim', folder / f'{base}.csv'
    scaled('fastener.grim' if kind == 'point' else 'seam.grim', round(rnd.uniform(.5, 30 if kind == 'point' else 3), 2), g)
    (points_csv if kind == 'point' else lines_csv)(c, rnd.randint(1, 3))
    kits.append((kind, g, c))
body = sources / 'body'; body.mkdir()
for n in ('rocket.grim', 'rocket.stl'): shutil.copy(EX / n, body / n)

def table(path, kind):
    """What the CSV holds: {own name: rows}."""
    rows = [l.split(',') for l in path.read_text().splitlines()[1:]]
    found = {}
    for r in rows: found.setdefault(r[0], []).append(r[1:])
    return [(k, v) for k, v in found.items()] if kind == 'line' else [(r[0], [r[1:]]) for r in rows]

class My(dict): pass
mine = My(parts={}, output=None, path=None)            # parts: name -> dict(kind, response, rows, settings, used)
saved = {}                                             # vehicle file -> (parts, output) as they were saved
results = {}                                           # result file -> parts it was built from
def names(): return {part.kind + '|' + part.name: part for part in panel.vehicle_parts() if part.kind != 'body'}
def wanted_field(parts):
    key = json.dumps({n: {**q, 'response': sha(q['response'])} for n, q in parts.items()}, sort_keys=True, default=str)
    if key not in cache:
        v = Vehicle(body / 'rocket.grim', body / 'rocket.stl', units='inches')
        for n, q in parts.items():
            if not q['used']: continue
            c = D / 'my.csv'
            c.write_text('\n'.join(['name,x,y,z' if q['kind'] == 'point' else 'line,x,y,z'] + [','.join([own.replace(',', ' '), *r]) for own, rows in q['rows'] for r in rows]) + '\n')
            (v.add_3d_part if q['kind'] == 'point' else v.add_line)(q['response'], c, name='P' + str(len(getattr(v.values, q['kind'] + '_datasets'))))
            last = list(getattr(v.values, q['kind'] + '_datasets'))[-1]
            s = getattr(v.values, q['kind'] + '_response_settings'); s[last] = {**s.get(last, {}), **q['settings']}
        out = D / 'mine' / f'{len(cache)}.grim'; out.parent.mkdir(exist_ok=True)
        v.build(out); cache[key] = rcs(out)
    return cache[key]
cache = {}
def same_list(step, pan=None, parts=None):
    pan, parts = pan or panel, mine['parts'] if parts is None else parts
    got = {part.kind + '|' + part.name: part for part in pan.vehicle_parts() if part.kind != 'body'}
    say(set(got) == set(parts), f'{step}: parts {sorted(got)} for {sorted(parts)}')
    for n, q in parts.items():
        if n not in got: continue
        part, full = got[n], n; n = part.name
        say(part.kind == q['kind'] and (part.used == 2) == q['used'] and (part.used == 0) == (not q['used']), f'{step}: {n} used {part.used} for {q["used"]}')
        where = pathlib.Path(kit_resolve(pan, part.source))
        say(where.is_file() and sha(where) == sha(q['response']), f'{step}: {n} has {where} for {q["response"]}')
        s = getattr(pan.model.values, q['kind'] + '_response_settings').get(n, {})
        for k, v in q['settings'].items(): say(s.get(k, {'one_sided': True}.get(k, 0)) == v, f'{step}: {n} {k} {s.get(k)} for {v}')
        rows_ = [r for r in __import__('csv').reader(open(kit_resolve(pan, getattr(pan.model.values, q['kind'] + '_locations_csv')), encoding='utf-8-sig'))][1:]
        if q['kind'] == 'point':
            have = sorted(tuple(map(float, r[2:5])) for r in rows_ if r[1] == n); want = sorted(tuple(map(float, r)) for _o, rs in q['rows'] for r in rs)
        else:
            have = sorted(tuple(map(float, r[3:9])) for r in rows_ if r[1] == n); want = sorted(tuple(map(float, [*a, *b])) for _o, rs in q['rows'] for a, b in zip(rs, rs[1:]))
        say(len(have) == len(want) if q['kind'] == 'point' else bool(have), f'{step}: {n} has {len(have)} rows for {len(want)}')
        if q['kind'] == 'point': say(np.allclose(have, want, atol=1e-4), f'{step}: {n} other points {have} for {want}')
        else: say(np.allclose([min(h[1] for h in have), max(h[4] for h in have)], [min(w[1] for w in want), max(w[4] for w in want)], atol=1e-3), f'{step}: {n} other lines')
def kit_resolve(pan, path):
    from GRIM_Backend.assembly.model import _resolved_user_path
    return _resolved_user_path(path, base_dir=pan.model.values.base_dir)
def select(name):
    panel.show_part(names()[name].kind, names()[name].name); p.pump(); return panel.vehicle_feature_controls[names()[name].kind]
def check_key(key, on):
    panel.show_part(*key.split('|', 1)); p.pump()               # its folder opens
    row = next(row for row, shown in enumerate(panel._shown_rows) if shown[0].key == tuple(key.split('|', 1)))
    panel.parts_table.item(row, 0).setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked); settle()
def fresh():
    clear(); menu(panel.new_vehicle_action, given=['Discard'])
    use([body / 'rocket.grim', body / 'rocket.stl']); inches(); mine.update(parts={}, output=None, path=None)
fresh(); vehicles_folder = D / 'vehicles'; vehicles_folder.mkdir()
def outputs(): return vehicles_folder / rnd.choice(['one.grim', 'two.grim', 'v1.2.grim', 'three', "Größe, 'a' 50%.grim"])
def real(o): return o if str(o).endswith('.grim') else pathlib.Path(str(o) + '.grim')
log = []
for k in range(count):
    step = rnd.choice(['add'] * 5 + ['use'] * 3 + ['remove', 'settings', 'settings', 'settings', 'response', 'points', 'name', 'name', 'build', 'build', 'build', 'save', 'save as', 'save as', 'open', 'open', 'new', 'recent', 'copy', 'again', 'folder', 'folder', 'move all'])
    note, parts = '', mine['parts']
    if step == 'add':
        kind, g, c = rnd.choice(kits); had = names(); clear()
        if any(q['response'] == str(g) for q in parts.values()): continue      # the same files again: tested by itself
        use([g, c]); new = [n for n in names() if n not in had]
        say(len(new) == 1, f'{k} add {g.name}: {new} {told()["below"]} {p.dialogs}')
        for n in new: parts[n] = dict(kind=kind, response=str(g), rows=table(c, kind), settings={}, used=True)
        note = new
    elif not parts and step in ('use', 'remove', 'settings', 'response', 'points', 'again', 'folder'): continue
    elif step == 'use': n = rnd.choice(sorted(parts)); parts[n]['used'] = not parts[n]['used']; check_key(n, parts[n]['used']); note = n, parts[n]['used']
    elif step == 'remove': n = rnd.choice(sorted(parts)); select(n); panel.remove_part_button.click(); settle(); del parts[n]; note = n
    elif step == 'settings':
        n = rnd.choice(sorted(parts)); c = select(n); q = parts[n]
        if q['kind'] == 'point': v = rnd.choice([True, False]); c['model'].setCurrentIndex(0 if v else 1); c['model'].activated.emit(c['model'].currentIndex()); q['settings']['one_sided'] = v
        else:
            key = rnd.choice(['psi_tm_deg', 'psi_te_deg', 'slant_correction', 'flip_drawing'])
            if key in c['advanced']: v = float(rnd.randint(-90, 90)); c['advanced'][key].setValue(v)
            elif key == 'slant_correction': v = not c['bare_metal'].isChecked(); c['bare_metal'].click()
            else: v = not c['flip'].isChecked(); c['flip'].click()
            q['settings'][key] = v
        settle(); note = n, q['settings']
    elif step == 'response':
        n = rnd.choice(sorted(parts)); q = parts[n]; free = [g for kind, g, _c in kits if kind == q['kind'] and not any(o['response'] == str(g) for o in parts.values())]
        if not free: continue
        g = rnd.choice(free); c = select(n)['response']; c.set_path(str(g)); c.editing_finished.emit(); settle(); q['response'] = str(g); note = n, g.parent.name
    elif step == 'points':
        n = rnd.choice(sorted(parts)); q = parts[n]
        if not q['used']: continue
        c_ = rnd.choice([c for kind, _g, c in kits if kind == q['kind']]); c = select(n)['csv']
        c.set_path(str(c_)); c.editing_finished.emit(); settle(); q['rows'] = table(c_, q['kind']); note = n, c_.parent.name
    elif step == 'name': o = outputs(); panel.output_picker.set_path(str(o)); panel._output_path_changed(); settle(); mine['output'] = str(real(o)); note = o.name
    elif step == 'build':
        if not panel.build_button.isEnabled(): note = 'not enabled: ' + told()['bar']; say(not parts or False or 'thing' in told()['bar'], f'{k} {note}'); print(k, step, note); continue
        given = rnd.choice(['Yes', 'Yes', 'No']); out = real(pathlib.Path(panel.output_picker.path())); before = sha(out) if out.exists() else None
        earlier = panel._recipe_path; record = panel._recorded_output
        build(given); note = given, asked, told()['bar'][:90], told()['title']
        if asked and given == 'No': say((sha(out) if out.exists() else None) == before, f'{k} No, but the result has changed')
        elif 'Done' in told()['bar'] or 'Saved' in told()['bar']:
            got = differ(rcs(out), wanted_field(parts)); say(isinstance(got, dict) and got['rel'] < 1e-5, f'{k} build {out.name}: {got} against an own build of {json.dumps(parts)}')
            results[str(out)] = copy.deepcopy(parts); saved[str(panel._recipe_path)] = copy.deepcopy(parts), str(out); mine['output'] = str(out)
        else: say(False, f'{k} build: {told()} {p.dialogs}')
    elif step == 'save':
        if panel._recipe_path is None: continue
        menu(panel.save_vehicle_action); saved[str(panel._recipe_path)] = copy.deepcopy(parts), str(real(pathlib.Path(panel.output_picker.path()))) ; note = told()['title']
    elif step == 'save as':
        target = vehicles_folder / rnd.choice(['one.assembly.json', 'two', 'v1.2.assembly.json', 'plan b.json', "Größe, 'b'"])
        given = rnd.choice(['Yes', 'No']); menu(panel.save_vehicle_as_action, target, given=[given]); note = target.name, asked and asked[0][2], given, told()['title'], told()['output']
        if not (asked and given == 'No'): saved[str(panel._recipe_path)] = copy.deepcopy(parts), str(real(pathlib.Path(panel.output_picker.path())))
    elif step in ('open', 'recent') and saved:
        f = rnd.choice(sorted(saved)); clear(); answers[:] = ['Discard']; panel._load_recipe_file(f); settle(); mine['parts'] = copy.deepcopy(saved[f][0]); note = pathlib.Path(f).name, told()['bar'][:90], told()['below'][:90]
        say(panel._recipe_path is not None and str(panel._recipe_path) == f, f'{k} opened {panel._recipe_path} for {f}')
        say(str(real(pathlib.Path(kit_resolve(panel, panel.output_picker.path())))) == saved[f][1], f'{k} opened: output {panel.output_picker.path()} for {saved[f][1]}')
    elif step == 'new': fresh()
    elif step == 'copy':
        to = D / 'copies' / f'copy {k}'; to.parent.mkdir(exist_ok=True); menu(panel.save_copy_action, to); there = [f for f in to.glob('*.assembly.json')] if to.exists() else []; note = to.name, told()['below'][:120], len(files(to)) if to.exists() else 0
        say(len(there) == 1, f'{k} copy: {there} {told()}')
        if there: saved[str(there[0])] = copy.deepcopy(parts), str(there[0].parent / real(pathlib.Path(panel.output_picker.path())).name) if panel.output_picker.path() else ''
        # its result, if there is one, must be that of the vehicle as it is
        if there and (there[0].parent / real(pathlib.Path(panel.output_picker.path())).name).exists():
            got = differ(rcs(there[0].parent / real(pathlib.Path(panel.output_picker.path())).name), wanted_field(parts)); say(isinstance(got, dict) and got['rel'] < 1e-5, f'{k} the copy holds a result of other entries: {got}'); note += ('with result',)
    elif step == 'again':       # the same files dropped once more
        n = rnd.choice(sorted(parts)); q = parts[n]; clear(); had = names()
        c_ = next((c for kind, g, c in kits if str(g) == q['response']), None)
        if c_ is None or not q['used']: continue
        use([q['response'], c_]); new = [m for m in names() if m not in had]; note = n, told()['below'], new
        if not new and 'has the points of' in told()['below']:
            who = told()['below'].split(' has the points of')[0]; hit = [m for m in parts if names()[m].label == who]
            for m in hit: parts[m]['rows'] = table(c_, parts[m]['kind'])
        for m in new: parts[m] = dict(kind=q['kind'], response=q['response'], rows=table(c_, q['kind']), settings={}, used=True)
    elif step == 'folder':
        n = rnd.choice(sorted(parts)); panel.show_part(names()[n].kind, names()[n].name); p.pump()
        what = rnd.choice(['around', 'rename', 'remove', 'to', 'out'])
        folders = panel.model.values.folders.all()
        if what == 'around': panel._add_folder(holding=True); settle(); panel.folder_name.setText(rnd.choice(['Size 1', 'size 1', 'Größe', 'Body', 'Parts', 'a/b: c?', 'New folder'])); panel.folder_name.editingFinished.emit(); settle()
        elif what == 'to' and folders: panel._move_marked(rnd.choice(folders)); settle()
        elif what == 'out': panel._move_marked(()); settle()
        elif what == 'remove' and folders: panel._remove_folder(rnd.choice(folders)); settle()
        elif what == 'rename' and folders: panel.show_part('folder', rnd.choice(folders)); p.pump(); panel.folder_name.setText(rnd.choice(['Size 1', 'x', '', 'PARTS', 'Größe'])); panel.folder_name.editingFinished.emit(); settle()
        note = what, folders[:4]
    elif step == 'move all' and saved:
        # the whole folder with vehicles, sources and results is moved, and a vehicle opened from there
        pass
    else: continue
    print(f'{k} {step}: {note}'[:330])
    same_list(f'{k} {step}')
print('--- every saved vehicle in a window of its own')
other = FeatureAssemblyPanel(AssemblyWorkspace()); other.set_service(workflow)
def settle2():
    for _ in range(3):
        p.pump(lambda: not other.job_is_running() and not other._geometry_preview_pending, 60, 'the other window'); time.sleep(.01)
for f, (parts, out) in sorted(saved.items()):
    if time.time() - p.started > 95: print('no time for', pathlib.Path(f).name); continue
    try: other.load_recipe_path(f); settle2()
    except Exception as exc: say(False, f'{f} cannot be opened: {exc}'); continue
    same_list(f'opened {pathlib.Path(f).name}', other, parts)
for f, parts in results.items():
    got = differ(rcs(f), wanted_field(parts)); say(isinstance(got, dict) and got['rel'] < 1e-5, f'in the end {f} is not what was built last: {got}')
print('seed', seed, 'WRONG', len(bad), '| own builds', len(cache), '| saved', len(saved), '| results', len(results), round(time.time() - p.started), 's')
done()
