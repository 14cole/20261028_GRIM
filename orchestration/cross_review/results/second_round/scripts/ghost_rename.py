"""CEM Tools, Rename: random names, keywords and folders against an own model. ghost_rename.py CHECKOUT SEED SECONDS
A copy must hold what its source held before; nothing may be replaced unless overwrite is on; a refusal leaves every file as it was; no temporary files stay."""
import sys, time, random, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(sys.argv[1]).resolve() / 'tools/GHOST'))
from ghost_backend.data_tools.cem_tools.operations import rename_files
rnd = random.Random(int(sys.argv[2])); end = time.time() + float(sys.argv[3]); n = dict(cases=0, done=0, refused=0, refused_without_need=0, WRONG=0)
def content(folder): return {p.name: p.read_text() for p in folder.iterdir() if p.is_file()}
while time.time() < end:
    with tempfile.TemporaryDirectory(dir='.') as base:
        source = Path(base) / 'in'; source.mkdir(); other = rnd.random() < .4; target = Path(base) / 'out' if other else source; target.mkdir(exist_ok=True)
        names = {''.join(rnd.choice('ab') for _ in range(rnd.randint(1, 4))) + '.grim' for _ in range(rnd.randint(1, 6))}; [(source / x).write_text('source ' + x) for x in names]
        if other: [(target / x).write_text('target ' + x) for x in {''.join(rnd.choice('ab') for _ in range(rnd.randint(1, 4))) + '.grim' for _ in range(rnd.randint(0, 3))}]
        key, new = rnd.choice(['a', 'b', 'ab', 'ba', 'aa']), rnd.choice(['', 'a', 'b', 'aa', 'ab', 'c', 'bab']); place = rnd.random() < .4 and not other; over = rnd.random() < .4
        before, there = content(source), content(target); plan = {x: x[:-5].replace(key, new) + '.grim' for x in names if key in x[:-5] and key != new}; clash = len(set(plan.values())) < len(plan) or any(v == '.grim' for v in plan.values())
        try: rename_files(str(source), None if place else str(target), key, new, in_place=place, overwrite=over); ok = True
        except Exception as e: ok, why = False, f'{type(e).__name__}: {e}'
        after, now = content(source), content(target); n['cases'] += 1; n['done' if ok else 'refused'] += 1
        if ok:
            want = dict(there)
            if place: want = {k: v for k, v in want.items() if k not in plan}
            want.update({v: before[k] for k, v in plan.items()}); good = now == want and (after == before if other else True) and (over or all(there.get(v) in (None, before[k]) or place and v in plan for k, v in plan.items()))
        else:
            good = after == before and now == there; need = clash or not plan or any(k == v for k, v in plan.items()) or not over and any(v in there and not (place and v in plan) for v in plan.values()); n['refused_without_need'] += not need
            if not need and n['refused_without_need'] < 4: print('refused', sorted(before), key, '->', new, 'in place' if place else 'copy', 'overwrite' if over else '', why[:120])
        if not good:
            n['WRONG'] += 1
            if n['WRONG'] < 5: print('WRONG', dict(before=before, there=there if other else '', key=key, new=new, in_place=place, overwrite=over, ok=ok, now=now))
print(Path(sys.argv[1]).name, n)
