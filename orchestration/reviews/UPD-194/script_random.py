"""Random work in Plotting, then the recorded script by itself: it must give the files that GRIM saved, or stop, or warn.

script_random.py CHECKOUT SEED...   Started like the scripts of the second review round (run.sh). Steps: load, add, subtract, offset, save (also over
loaded files), another program replacing a file, Clear, delete a row. For each session:
  - the script ends without a warning: every file that GRIM saved since the last Clear is the same again, also in a second run;
  - it warns: a loaded file was replaced and GRIM never looked again;
  - it stops: a file was replaced (or saved over) after it was loaded. A stop without that is a false alarm.
Known limit: GRIM saved data over the file that they came from. The script writes that file itself, so it can't tell if another program replaces it later.
"""
import random, shutil, subprocess, sys, time
from pathlib import Path
from win import *
from GRIM_Backend.io.loaders import file_identity
from GRIM_Backend.ui import dataset_actions
box = dataset_actions.QMessageBox; box.question = staticmethod(lambda *a, **k: box.StandardButton.Yes); box.critical = staticmethod(lambda *a, **k: print('   critical', a[1:3]))
numbers = []; dataset_actions.QInputDialog.getDouble = staticmethod(lambda *a, **k: (numbers.pop(0), True))
az, f = np.arange(-6., 7.), np.linspace(8, 12, 5); units = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz', 'rcs_log_unit': 'dBsm', 'rcs_linear_quantity': 'sigma_3d'}
values = lambda path: RcsGrid_.load(str(path)).rcs
from GRIM_Backend.datasets.grid import RcsGrid as RcsGrid_
rows = lambda: W.table.rowCount(); identity = file_identity
wrong = sessions = same = stopped = warned = limits = 0
def write(path, rng):
    RcsGrid_(az, [0.], f, ['VV'], (rng.normal(size=(13, 1, 5, 1)) + 1j * rng.normal(size=(13, 1, 5, 1))), units=units).save(str(path)); time.sleep(.002)
def grown(action, what):
    n = rows(); action(); p.pump(lambda: rows() > n, 20, what); wait()
def session(seed):
    global wrong, sessions, same, stopped, warned, limits
    rnd, rng = random.Random(seed), np.random.default_rng(seed); folder = Path(f'w{seed}').resolve(); shutil.rmtree(folder, ignore_errors=True); folder.mkdir(); log = []
    while rows(): W.table.selectAll(); W._delete_selected_datasets(); p.pump()
    W.python_recorder.clear(); names = [folder / f'{c}.grim' for c in 'abc']
    for path in names: write(path, rng)
    loaded, saved, own, limit = {}, {}, set(), set()          # path: identities it was loaded with; path: what GRIM saved; loaded files that GRIM saved over; those that another program replaced later
    for _ in range(rnd.randint(4, 14)):
        step = rnd.choice(['load', 'load', 'add', 'sub', 'offset', 'offset', 'save', 'save', 'save over', 'replace', 'clear', 'delete'])
        if step == 'load' or not rows():
            path = rnd.choice(names); grown(lambda: W._handle_files_dropped([str(path)]), 'loading'); loaded.setdefault(path, set()).add(identity(path)); log.append(f'load {path.name}')
        elif step in ('add', 'sub') and rows() > 1:
            pair = rnd.sample(range(rows()), 2); pick(*pair); grown((W.btn_coherent_add if step == 'add' else W.btn_coherent_sub).click, step); log.append(f'{step} {pair}')
        elif step == 'offset':
            row = rnd.randrange(rows()); pick(row); numbers.append(rnd.choice([1., 2., -3.])); grown(W.btn_offset.click, 'offset'); log.append(f'offset {row}')
        elif step in ('save', 'save over'):
            row = rnd.randrange(rows()); path = folder / f'{rnd.choice("xyz")}.grim' if step == 'save' else rnd.choice(names); pick(row); before = identity(path) if path.exists() else None
            W._save_dataset_plan([(row, ds(row), str(path))], dialog_title='Save'); p.pump(lambda: identity(path) not in (None, before), 20, 'saving'); wait(); saved[path] = values(path); own |= {path} & set(loaded); limit.discard(path); loaded.setdefault(path, set()).add(identity(path)); log.append(f'save {row} as {path.name}')
            if path not in names: names.append(path)
        elif step == 'replace': path = rnd.choice(names); write(path, rng); limit |= {path} & own; saved.pop(path, None); log.append(f'another program writes {path.name}')
        elif step == 'clear': W.python_recorder.clear(); saved.clear(); own.clear(); limit.clear(); log.append('Clear')
        elif step == 'delete' and rows() > 2: row = rnd.randrange(rows()); pick(row); W._delete_selected_datasets(); p.pump(); log.append(f'delete {row}')
        p.pump(); time.sleep(.002)
    script = W.python_recorder.script; (folder / 'script.py').write_text(script, encoding='utf-8'); sessions += 1
    changed = {path.name for path, when in loaded.items() if not path.exists() or any(i != identity(path) for i in when)}; bad = []
    for turn in (1, 2):
        run = subprocess.run([sys.executable, str(folder / 'script.py')], capture_output=True, text=True, timeout=60); said = [l for l in run.stderr.split('\n') if 'is not the file' in l or 'was replaced after' in l or 'Saving here would overwrite' in l]
        if run.returncode:
            stopped += turn == 1
            if not said: bad.append(f'run {turn} ends with {run.stderr[-300:]}')
            elif not changed: bad.append(f'run {turn} stops without a reason: {said[-1][:200]}')
            break
        if said:
            warned += turn == 1
            if not changed: bad.append(f'run {turn} warns without a reason: {said[-1][:200]}')
            break
        same += turn == 1
        for path, was in saved.items():
            now = values(path)
            if now.shape != was.shape or np.abs(now - was).max() > 1e-6 * np.abs(was).max(): bad.append(f'run {turn}: {path.name} is not what GRIM saved, off by {np.abs(now - was).max():.3g}')
    if bad and limit and all('is not what GRIM saved' in b for b in bad): limits += 1; return
    if bad: wrong += 1; print(f'WRONG seed {seed}: {bad}\n   steps: {"; ".join(log)}\n   changed after a load: {sorted(changed)}\n' + '\n'.join('      ' + l for l in script.split('    raise\n', 1)[-1].split('\n') if l.strip())[:3500], flush=True)
    shutil.rmtree(folder, ignore_errors=True)
began = time.time(); first, last = int(sys.argv[2]), int(sys.argv[3])
for seed in range(first, last):
    if time.time() - began > float(sys.argv[4] if len(sys.argv) > 4 else 75): break
    session(seed)
print(f'=== {sessions} sessions: {same} scripts give what GRIM saved, {stopped} stop, {warned} warn, {limits} at the known limit, {wrong} WRONG; {time.time() - began:.0f} s')
done()
