"""FREDDY's project files: what a window saves must open again, and a damaged file must not open as something else.

projects.py FOLDER_WITH_FREDDY write OUT SEED COUNT       windows with random entries, each saved as OUT/NNN.json
projects.py FOLDER_WITH_FREDDY read IN OUT.json [one]     open each project and write down what the window then holds
                                                          (each in a new window, or with "one" all in the same window)
projects.py FOLDER_WITH_FREDDY damaged SEED SECONDS       one entry of a random project damaged, opened over another project
projects.py compare OLD.json NEW.json                     do two versions read the same

FOLDER_WITH_FREDDY holds tools/FREDDY (a checkout, or an earlier version unpacked with git archive).
"""
import collections
import dataclasses
import json
import os
import random
import sys
import time
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ABSENT = '(absent)'
ROWS = 'frequency_ghz,eps_real,eps_imag,mu_real,mu_imag\n1,3,-0.1,1,0\n30,3,-0.1,1,0\n'


def compare(old, new):
    old, new = (json.loads(Path(p).read_text()) for p in (old, new))
    counts = collections.Counter()
    for name in sorted(old.keys() | new.keys()):
        a, b = old.get(name), new.get(name)
        if a == b:
            counts['the same' + (', refused by both' if isinstance(a, str) else '')] += 1
            continue
        counts['different'] += 1
        if isinstance(a, str) or isinstance(b, str):
            print(name, '|', a if isinstance(a, str) else 'opens', '|', b if isinstance(b, str) else 'opens')
        else:
            print(name, *(f'{"/".join(map(str, p))}: {x!r} -> {y!r}' for p, x, y in list(differences(a, b))[:6]), sep=' | ')
    print('===', dict(counts))


def differences(a, b, path=()):
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(a.keys() | b.keys(), key=str):
            yield from differences(a.get(key, ABSENT), b.get(key, ABSENT), (*path, key))
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from differences(x, y, (*path, i))
    elif a != b or type(a) is not type(b) and not (type(a) in (int, float) and type(b) in (int, float)):
        yield path, a, b


if sys.argv[1] == 'compare':
    compare(*sys.argv[2:4])
    sys.exit()

ROOT = Path(sys.argv[1]).resolve()/'tools'/'FREDDY'
sys.path.insert(0, str(ROOT))
from ibc import ui_controls  # noqa: E402

COMBOS = {}
bind = ui_controls.bind_combo_box


def remembering(var, combo):
    COMBOS[id(var)] = combo
    return bind(var, combo)


ui_controls.bind_combo_box = remembering
from PySide6.QtWidgets import QApplication  # noqa: E402
from ibc import ui  # noqa: E402
from ibc.compute import LayerConfig  # noqa: E402

APP = QApplication.instance() or QApplication([])
FIELDS = {f.name for f in dataclasses.fields(LayerConfig)}
TOLD = []
for kind in ('showerror', 'showwarning', 'showinfo'):
    setattr(ui.messagebox, kind, lambda title='', text='', *_, kind=kind, **__: TOLD.append((kind, title, text)))


def state_of(gui):
    return json.loads(json.dumps(gui._collect_project_state()))


def number(rng, low=0.01, high=50.):
    value = rng.uniform(low, high)
    return rng.choice((f'{value:.3g}', f'{value:.6f}', str(round(value)), f' {value:.2f} '))


def layer(rng, files):
    kind = rng.choice(('file', 'file', 'file', 'two', 'sheet', 'constant'))
    more = {}
    if kind == 'sheet':
        config = dict(thickness_in=0, anisotropic=False, file_0deg='', file_90deg='', polarization_deg=0., is_sheet=True,
                      sheet_resistance=rng.uniform(1, 2000))
        if rng.random() < .4:
            more.update(inv_rs_min=10., inv_rs_max=rng.uniform(20, 900), inv_rs_accuracy=rng.choice((None, 1.)))
    else:
        config = dict(thickness_in=rng.uniform(.001, 1), anisotropic=kind == 'two', file_0deg=rng.choice(files),
                      file_90deg=rng.choice(files) if kind == 'two' else '', polarization_deg=rng.choice((0., 90.)) if kind == 'two' else 0.)
        if kind == 'constant':
            config.update(file_0deg='', file_90deg='', material_source='constant', constant_eps_real=rng.uniform(1, 9), constant_eps_imag=-rng.random(),
                          constant_mu_real=rng.uniform(1, 3), constant_mu_imag=-rng.random())
        if rng.random() < .4:
            more.update(inv_t_min_in=.01, inv_t_max_in=rng.uniform(.02, 1), inv_t_accuracy_in=rng.choice((None, .001)))
    if 'tolerances' in FIELDS and rng.random() < .5:
        names = ('sheet_resistance',) if kind == 'sheet' else ('thickness', 'eps_real', 'eps_imag', 'mu_real', 'mu_imag')
        from ibc.tolerance_config import DISTRIBUTIONS
        more['tolerances'] = {name: dict(bound=rng.uniform(0, 9), units=rng.choice(('%', 'Absolute')), distribution=rng.choice(DISTRIBUTIONS),
                                         group=rng.choice(('', 'press', 'batch 7')), loading=rng.uniform(-1, 1))
                              for name in names if rng.random() < .5}
    config.update(more)
    if not config.keys() <= FIELDS:  # an earlier version without constant materials
        return layer(rng, files)
    return LayerConfig(**config)


def fill(gui, rng, folder, wild=.0):
    """Random entries on all pages, as a user could leave them."""
    files = [str(folder/name) for name in ('a.csv', 'b.csv', 'deep/c d.csv', 'gone.csv')]
    (folder/'deep').mkdir(parents=True, exist_ok=True)
    for name in files[:3]:
        Path(name).write_text(ROWS)
    gui.layers = [layer(rng, files) for _ in range(rng.choice((0, 1, 2, 3, 5)))]
    components = []
    for _ in range(rng.choice((0, 1, 2, 4))):
        low = rng.uniform(0, 60)
        raw = dict(file=rng.choice(files), parts=rng.uniform(0, 90), min=low, max=rng.uniform(low, 100), density=rng.choice((0, rng.uniform(.5, 8))))
        if rng.random() < .4:
            raw.update(shape=rng.choice(('flake', 'fiber', 'sphere')), aspect=rng.uniform(1.5, 40), orientation=rng.choice(('random', 'in-plane')))
        try:
            components.append(gui._coerce_mix_component(raw))
        except (TypeError, ValueError):
            pass
    gui.mix_components = components
    gui._refresh_layers()
    for name, var in sorted(vars(gui).items()):
        if not name.endswith('_var') or rng.random() < .3:
            continue
        if isinstance(var, ui_controls.BooleanVar):
            var.set(rng.random() < .5)
        elif isinstance(var, ui_controls.StringVar):
            combo = COMBOS.get(id(var))
            if combo is not None:
                if combo.count():
                    var.set(combo.itemText(rng.randrange(combo.count())))
                continue
            text = var.get()
            try:
                float(text)
                value = number(rng) if name != 'inv_requirement_db_var' else f'{-rng.uniform(1, 40):.1f}'
                if text.isdigit() and name != 'inv_requirement_db_var':
                    value = str(rng.randrange(1, 500))
            except ValueError:
                if name in ('status_var', 'project_path_var'):
                    continue
                value = '8, 9.5, 12' if 'list' in name else rng.choice((files[0], '')) if any(k in name for k in ('output', 'file', 'dir')) else rng.choice(('', 'a word'))
            if rng.random() < wild:
                value = rng.choice(('', 'abc', '1e999', '-', 'nan'))
            var.set(value)
    gui.angle_compare_both.setChecked(rng.random() < .3)
    try:
        gui.thickness_tab.restore_setup(dict(f_start=number(rng, 1, 5), f_stop=number(rng, 6, 20), f_step='0.5', a_start='0', a_stop=str(rng.randrange(1, 80)),
                                             a_step='7', polarization=rng.choice(('TE', 'TM', 'Both')), target=str(-rng.randrange(1, 60)), mode='Envelope'))
    except Exception as exc:
        TOLD.append(('setup', type(exc).__name__, str(exc)))
    if rng.random() < .5:
        gui.robust_settings.restore(dict(samples=rng.choice((16, 32, 128)), seed=rng.randrange(999), repeats=rng.choice((2, 3)), levels=rng.choice((1, 2))))
    if hasattr(gui, 'verification_sampling') and rng.random() < .5:
        gui.verification_sampling = dict(samples=rng.choice((64, 256)), seed=rng.randrange(999))
    if hasattr(gui, '_color_scale_controls'):
        for control in gui._color_scale_controls().values():
            control.limits = {key: (-rng.uniform(5, 40), rng.uniform(0, 4)) for key in ('metal_loss_db', 'other') if rng.random() < .3}
    APP.processEvents()


def window():
    gui = ui.ImpedanceGui()
    gui.is_dirty = lambda: False  # no question about unsaved entries
    return gui


def save(gui, path):
    TOLD.clear()
    gui.project_path = path
    return None if gui._save_project() else TOLD[-1][2]


def open_(gui, path):
    TOLD.clear()
    ui.filedialog.askopenfilename = lambda *_, **__: str(path)
    done = gui._load_project()
    errors = [text for kind, _, text in TOLD if kind == 'showerror']
    APP.processEvents()
    return None if done and not errors else 'refused: ' + ' '.join(errors)


def write(out, seed, count):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    rng, refused, written = random.Random(int(seed)), collections.Counter(), 0
    while written < int(count):
        gui = window()
        fill(gui, rng, out/'materials', wild=.02)
        path = out/f'{seed}_{written:03}.json'
        problem = save(gui, path)
        if problem:
            refused[problem[:80]] += 1
        else:
            written += 1
            path.with_suffix('.state').write_text(json.dumps(state_of(gui)))
        gui.deleteLater()
        APP.processEvents()
    print(f'{out.name}: {written} projects; not saved: {dict(refused)}')


def read(source, out, one):
    held, answers, gui = {}, {}, window() if one else None
    lost = collections.Counter()
    for path in sorted(Path(source).resolve().rglob('*.json')):
        name = str(path.relative_to(Path(source).resolve()))
        if not one:
            gui = window()
        answers[name] = open_(gui, path) or state_of(gui)
        saved = path.with_suffix('.state')
        if saved.exists():
            before = json.loads(saved.read_text())
            if isinstance(answers[name], str):
                lost[answers[name][:160]] += 1
            else:
                for place, a, b in differences(before, answers[name]):
                    lost['/'.join('*' if isinstance(p, int) else p for p in place)] += 1
                    held.setdefault('/'.join(map(str, place)), (name, a, b))
        if not one:
            gui.deleteLater()
            APP.processEvents()
    Path(out).write_text(json.dumps(answers))
    print(f'{len(answers)} projects, refused {sum(isinstance(a, str) for a in answers.values())}; not as they were saved: {dict(lost)}')
    for place, (name, a, b) in list(held.items())[:8]:
        print('  ', name, place, repr(a)[:80], '->', repr(b)[:80])


def entries(data, path=()):
    for key, value in data.items() if isinstance(data, dict) else enumerate(data):
        yield (*path, key)
        if isinstance(value, (dict, list)):
            yield from entries(value, (*path, key))


def at(data, path):
    for key in path:
        try:
            data = data[key]
        except (KeyError, IndexError, TypeError):
            return ABSENT
    return data


def damage(rng, state):
    path = rng.choice(list(entries(state)))
    *parents, key = path
    holder = at(state, parents)
    old = holder[key]
    ways = ['missing', 'null', 'other type', 'empty']
    if isinstance(holder, dict):
        ways += ['renamed', 'renamed']
    if isinstance(old, str) and old:
        ways += ['one letter'] * 3
    if isinstance(old, bool):
        ways += ['text'] * 3
    elif isinstance(old, (int, float)):
        ways += ['text number', 'nonsense', 'negative']
    way = rng.choice(ways)
    if way == 'missing':
        del holder[key]
    elif way == 'renamed':
        i = rng.randrange(len(key))
        holder[key[:i] + rng.choice('abcxyz_') + key[i + 1:]] = holder.pop(key)
    elif way == 'one letter':
        i = rng.randrange(len(old))
        holder[key] = old[:i] + rng.choice('abcxyz17') + old[i + 1:]
    else:
        holder[key] = {'null': None, 'other type': rng.choice(([], {}, 3, 'word', True)), 'empty': '', 'text': json.dumps(old), 'text number': str(old),
                       'nonsense': rng.choice(('1e999', 'abc', float('nan'))), 'negative': None if isinstance(old, (str, bool, dict, list, type(None))) else -old - 1}[way]
    return path, way, old, holder[key] if (key in holder if isinstance(holder, dict) else key < len(holder)) else ABSENT


def damaged(seed, seconds):
    from tempfile import TemporaryDirectory
    rng, counts, end = random.Random(int(seed)), collections.Counter(), time.time() + float(seconds)
    shown = collections.Counter()
    with TemporaryDirectory() as folder:
        folder = Path(folder)
        fresh = window()
        default = state_of(fresh)
        gui = window()
        while time.time() < end:
            fill(gui, rng, folder/'materials')
            if save(gui, folder/'good.json'):
                continue
            again = window()                                           # what the undamaged file gives
            if open_(again, folder/'good.json'):
                counts['an undamaged project refused'] += 1
                print('REFUSED', TOLD[-1])
                continue
            good = state_of(again)
            again.deleteLater()
            text = (folder/'good.json').read_text(encoding='utf-8')
            other = window()
            fill(other, rng, folder/'materials')
            if save(other, folder/'other.json'):
                continue
            before = state_of(other)
            for _ in range(12):
                data = json.loads(text)
                path, way, old, new = damage(rng, data['state'])
                (folder/'bad.json').write_text(json.dumps(data), encoding='utf-8')
                answer = open_(other, folder/'bad.json')
                held = state_of(other)
                if answer:
                    if held != before or other.project_path != folder/'other.json':
                        counts['refused, but the window changed'] += 1
                        print('CHANGED', path, way, repr(new)[:60], list(differences(before, held))[:3])
                    else:
                        counts['refused, window as before'] += 1
                    continue
                changes = {p: (a, b) for p, a, b in differences(good, held)}
                elsewhere = {p: v for p, v in changes.items() if p[:len(path)] != path}
                now = at(held, path)
                if not changes:
                    kind = 'opens as it was saved'
                elif way in ('missing', 'renamed') and path[0] == 'color_scales' and len(path) == 1:
                    kind = 'no fixed color scales: those of the session stay, as with a project without any'
                elif elsewhere and set(elsewhere) - {('controls', 'ibc_batch_layer')}:
                    kind = 'opens, another entry changed'
                elif way in ('missing', 'renamed') and now == at(default, path):
                    kind = f'{way}: the default'
                elif json.dumps(now) == json.dumps(new) or isinstance(new, str) and isinstance(now, str) and now == str(Path(new).absolute()) != str(new):
                    kind = 'opens with what the file says'
                else:
                    kind = 'opens as something else'
                counts[kind] += 1
                place = '/'.join('*' if isinstance(p, int) else p for p in path)
                if kind in ('opens as something else', 'opens, another entry changed') and shown[kind, place, way] < 1 and sum(shown.values()) < 40:
                    shown[kind, place, way] += 1
                    print(f'{kind}: {place} {way}: {str(old)[:40]!r} -> {str(new)[:40]!r}, held {str(now)[:40]!r}', {'/'.join(map(str, k)): v for k, v in list(elsewhere.items())[:2]})
                open_(other, folder/'other.json')
                before = state_of(other)
            other.deleteLater()
            APP.processEvents()
    print('===', sum(counts.values()), dict(counts))


if __name__ == '__main__':
    what, rest = sys.argv[2], sys.argv[3:]
    if what == 'write':
        write(*rest[:3])
    elif what == 'read':
        read(rest[0], rest[1], 'one' in rest[2:])
    else:
        damaged(*rest[:2])
    sys.stdout.flush()
    os._exit(0)
