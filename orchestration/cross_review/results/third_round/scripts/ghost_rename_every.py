"""CEM Tools, rename: random names and keywords, with every file of the folder locked in turn. Nothing may be lost.

usage: ghost_rename_every.py CHECKOUT SEED SECONDS
A locked file can be read, but not replaced, moved or deleted, as when another program on Windows has it open.
After an error the content of every source must still stand in the folder, under a name of its own and not a temporary one.
Without a lock, every target holds the content of its source.
"""
import itertools, os, pathlib, shutil, sys, tempfile, time
from collections import Counter
import numpy as np
from ghost_backend.data_tools.cem_tools import operations as op

rng = np.random.default_rng(int(sys.argv[2])); end = time.time() + float(sys.argv[3]); work = pathlib.Path(tempfile.mkdtemp())
real_replace, real_rename, real_unlink, real_remove, real_path = os.replace, os.rename, pathlib.Path.unlink, os.remove, (pathlib.Path.replace, pathlib.Path.rename)
locked = set(); count, wrong, shown = Counter(), Counter(), Counter()


def check(*paths):
    for path in paths:
        if pathlib.Path(path).name in locked and os.path.exists(path):
            raise PermissionError(13, 'The process cannot access the file because it is being used by another process', str(path))


def moved(real):
    def move(source, target, *more, **options):
        check(source, target); return real(source, target, *more, **options)
    return move


def path_moved(self, target):
    check(self, target); real_replace(self, target); return pathlib.Path(target)


os.replace, os.rename = moved(real_replace), moved(real_rename)
pathlib.Path.replace = pathlib.Path.rename = path_moved
pathlib.Path.unlink = lambda self, missing_ok=False: (check(self), real_unlink(self, missing_ok=missing_ok))[1]
os.remove = os.unlink = lambda path, *more, **options: (check(path), real_remove(path, *more, **options))[1]
number = itertools.count()


def run(names, keyword, replacement, mode, lock):
    folder = work / str(next(number)); folder.mkdir(); target = folder
    for name in names:
        (folder / name).write_text('content of ' + name)
    if mode == 'copies elsewhere':
        target = folder / 'out'; target.mkdir()
        for name in names[::2]:
            (target / name.replace(keyword, replacement)).write_text('older ' + name)
    locked.clear(); locked.update({lock} if lock else set()); error = None
    try:
        op.rename_files(folder, None if mode.startswith('in place') else target, keyword, replacement, in_place=mode.startswith('in place'), overwrite=mode != 'in place, no overwrite')
    except (op.CemToolError, OSError) as problem:
        error = f'{type(problem).__name__}: {str(problem)[:90]}'
    locked.clear()
    after = {path.name: path.read_text() for path in folder.iterdir() if path.is_file()}; there = {path.name: path.read_text() for path in target.iterdir() if path.is_file()}
    sources = [name for name in names if name.replace(keyword, replacement) != name]
    faults = []
    held = {text for name, text in after.items() if not name.startswith('.')}
    lost = [name for name in sources if 'content of ' + name not in held]
    if lost: faults.append(f'lost {lost}')
    left = [name for name in {**after, **there} if name.startswith('.')]
    if left: faults.append(f'temporary names left {len(left)}')
    if error is None:
        if any(there.get(name.replace(keyword, replacement)) != 'content of ' + name for name in sources): faults.append('a target holds something else')
        if mode.startswith('in place') and any(name in after and after[name] == 'content of ' + name for name in sources): faults.append('a source still stands')
    kind = f'{mode}, {"a file locked" if lock else "nothing locked"}'; count[kind] += 1
    if error: count[kind + ' (stopped with an error)'] += 1
    if faults:
        wrong[kind] += 1; shown[kind] += 1
        if shown[kind] <= 2: print(f'  {kind}: {names}, {keyword!r} to {replacement!r}, locked {lock}: {faults}; now {after}; {error}')
    shutil.rmtree(folder)


while time.time() < end:
    letters = 'ab'; keyword = ''.join(rng.choice(list(letters), rng.integers(1, 3))); replacement = ''.join(rng.choice(list(letters + 'c'), rng.integers(1, 4)))
    if keyword == replacement: continue
    names = sorted({''.join(rng.choice(list(letters), rng.integers(1, 6))) + '.txt' for _ in range(rng.integers(2, 7))})
    chain = names[0]
    for _ in range(int(rng.integers(0, 4))):        # files whose new names are taken, one after the other
        chain = chain.replace(keyword, replacement)
        if len(chain) < 40: names = sorted({*names, chain})
    targets = [name.replace(keyword, replacement) for name in names if name.replace(keyword, replacement) != name]
    if not targets or len(set(targets)) != len(targets): continue
    for mode in ('copies in the same folder', 'copies elsewhere', 'in place', 'in place, no overwrite'):
        for lock in (None, *names):
            run(names, keyword, replacement, mode, lock)
for kind in sorted(count):
    print(f'{kind:75s} {count[kind]:6d}' + (f'   wrong {wrong[kind]}' if '(stopped' not in kind else ''))
shutil.rmtree(work, ignore_errors=True)
