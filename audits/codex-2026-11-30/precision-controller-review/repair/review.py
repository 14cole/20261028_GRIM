"""Recompute the repair review from Claude's pinned raw comparisons and local public replays."""
import json
from collections import Counter
from pathlib import Path
from statistics import median

import numpy as np


root = Path(__file__).resolve().parent
upstream = root / 'upstream/results'

def read(name):
    return json.loads(name.read_text())


def records(name):
    return [json.loads(line) for line in name.read_text().splitlines()]


def identity(row):
    return row['fixture'], row['ratio'], row['layers']


def relative(a, b):
    return float(np.max(np.abs(a - b)) / np.max(np.abs(b)))


original = records(upstream / 'sweep_grading.jsonl')
patched = records(upstream / 'sweep_grading_patched.jsonl')
stalls = [row for row in original if 'no_result' in row]
assert {identity(row) for row in stalls} == {identity(row) for row in patched}
assert all('exit 124' in row['no_result'] for row in stalls)
assert not any('no_result' in row for row in patched)
publications = {identity(row) for row in patched if row['published']}

ordinary = []
all_s = {'main': [], 'patched': []}
for first in sorted((upstream / 'p1c').glob('main__*__1.json')):
    _, case, _ = first.stem.split('__')
    times = {}
    for tree in all_s:
        times[tree] = [read(upstream / 'p1c' / f'{tree}__{case}__{n}.json')['solve_s'] for n in range(1, 6)]
        all_s[tree].extend(times[tree])
    with np.load(upstream / 'p1c' / f'main__{case}__1.npz') as a, np.load(upstream / 'p1c' / f'patched__{case}__1.npz') as b:
        field_delta = {p: relative(b[p], a[p]) for p in ['TE', 'TM']}
        assert all(a[p].shape == b[p].shape == (180,) for p in ['TE', 'TM'])
    ordinary.append(dict(case=case, times=times, median_ratio=median(times['patched'])/median(times['main']), field_delta=field_delta))

steep = []
for failure in sorted((upstream / 'p1b').glob('main__*.fail')):
    assert 'exit 124' in failure.read_text()
    case=failure.stem.split('__')[1]
    patched_result=read(upstream / 'p1b' / f'patched__{case}.json')
    assert patched_result['quality_passed']
    steep.append(dict(case=case, corrected_s=patched_result['solve_s']))

public={}
for meta in sorted((root/'results').glob('*.host.json')):
    name=meta.name.removesuffix('.host.json'); host=read(meta); result={'host':host}
    if not host['timed_out']:
        run=read(meta.with_name(name+'.json'))
        result.update(panels=run['panels'], reported_backend=run['factorization'], quality=run['quality']['passed'],mesh_certified=run['mesh_gate'])
    public[name]=result
with np.load(root/'results/regular-fixed-dense.npz') as d,np.load(root/'results/regular-fixed-compressed.npz') as c:
    same_mesh={p:relative(c[p],d[p]) for p in ['TE','TM']}
output=dict(upstream_ordinary=ordinary,all_fifty_per_version_s={k:sum(v) for k,v in all_s.items()},
            steep=steep,raw_sweep_rows=len(original),unique_sweep_inputs=len({identity(row) for row in original}),
            baseline_timeouts=len(stalls),patched_completed=len({identity(row) for row in patched}),
            patched_published_on_one_or_more_policies=len(publications),
            timeout_by_fixture=dict(Counter(row['fixture'] for row in stalls)),
            completed_by_refusal_only=[r for r in patched if identity(r) not in publications],
            public_notch=public,public_dense_vs_compressed=same_mesh)
print(json.dumps(output,indent=2))
