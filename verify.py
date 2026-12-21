"""Offline manifest and numerical consistency checks. Standard library, no model execution."""
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

root = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Assertions must be enabled")
if sys.argv[1:] != ['--regenerated']:
    assert len(sys.argv) == 1
    inventory = (root/'SHA256SUMS').read_text().splitlines()
    expected = set()
    for line in inventory:
        digest, name = line.split('  ', 1)
        f = root / name
        assert f.resolve().is_relative_to(root) and name not in expected
        assert hashlib.sha256(f.read_bytes()).hexdigest() == digest, name
        expected.add(name)
    assert {str(f.relative_to(root)) for f in (root/'results').glob('*.json')} == {
        n for n in expected if n.startswith('results/')}
    print(len(inventory), 'archived files verified')

def load(name):
    def invalid(raw):
        raise ValueError(raw)
    return json.loads((root/'results'/(name+'.json')).read_bytes(), parse_constant=invalid)

def fields(row):
    assert 0 <= row['peak'] == max(row['vv'], row['hh']) <= 1e-10
    assert row['misses'] == 0

big, small, timing, power = map(load, ['large','reduced','timing','power'])
labels = {'shield15','cards','magnetic','skew3750'}
arms = ('base','radial')
assert set(big) == set(small) == set(power) == labels
assert set(timing) == {'shield15','cards'}
all_rows = []
sample_max = []
for key in sorted(labels):
    large = big[key]
    fields(large['change'])
    assert large['size'] >= 15000
    for arm in arms:
        r = large[arm + '_capture']
        assert r['size'] == large['size'] and r['fields'] == large[arm]
        assert bool(r['pair_visits']) == (arm == 'radial')
        assert 0 <= r['sample'] <= 1e-11 and math.isfinite(r['condition'])
    for item in ('size', 'rhs', 'rank', 'entries', 'retained_MiB'):
        assert large['base_capture'][item] == large['radial_capture'][item]
    for prefix, record, count in [('',large,240), ('small',small[key],32)]:
        batch = record['batches']
        assert [x['columns'] for x in batch] == [256,105,256,105]
        sample = load('rows-' + prefix + key)
        assert set(sample) == {'TE','TM'}
        for offset, name in [(0,'TE'), (2,'TM')]:
            channel = sample[name]
            assert channel['rows'] == count and channel['norm'] > 0
            assert len(channel['batches']) == 2
            for index, obs in enumerate(channel['batches'], offset):
                assert obs['columns'] == batch[index]['columns']
                assert obs['rhs'] == batch[index]['excitation']
                assert [e['method'] for e in obs['measurements']] == list(arms)
                for e in obs['measurements']:
                    assert e['above'] == 0 and 0 <= e['physical_max'] <= 1e-12
                if not prefix:
                    sample_max.append(obs['measurements'][1]['physical_max'])
    s = small[key]
    assert len(s['audits']) == 4
    for arm in arms:
        fields(s['comparison'][arm])
        for audit, batch in zip(s['audits'],s['batches']):
            assert audit['shape'] == [s['size'],batch['columns']]
            assert audit['b'] == batch['excitation']
            p,q,mp,mq = audit['audit'][arm]
            assert 0 <= p <= 1e-12 and 0 <= q <= 1e-12 and mp == mq == 0
            if arm == 'radial':
                all_rows.append((batch['columns'],p,q))
    t = power[key]
    fields(t['change'])
    for arm in arms:
        assert t[arm]['n'] == small[key]['size']
        assert min(t[arm]['scatter_extinction_min']) > 0
        assert max(t[arm]['scatter_extinction_max']) <= 1.00001
    for stat in ('reciprocity','scatter_extinction_min','scatter_extinction_max'):
        assert max(abs(a-b) for a,b in zip(t['base'][stat],t['radial'][stat])) < 1e-10

assert sum(r[0] for r in all_rows) == 2888
print('Reduced, 2888 columns per arm. Candidate max physical, equilibrated',
      max(r[1] for r in all_rows), max(r[2] for r in all_rows))
print('Large candidate sampled physical maximum', max(sample_max))
for key in sorted(timing):
    rows = timing[key]['pairs']
    assert len(rows) == 3 and {x['first'] for x in rows} == set(arms)
    for r in rows:
        for arm in arms:
            for field in ('fields','size','rhs','rank','entries','pair_visits','retained_MiB','sample'):
                assert r[arm][field] == big[key][arm+'_capture'][field]
    for metric, median in timing[key]['median'].items():
        deltas = [100*(r['radial'][metric]/r['base'][metric]-1) for r in rows]
        assert all(abs(r['pct'][metric]-d)<1e-10 for d,r in zip(deltas,rows))
        assert abs(statistics.median(deltas)-median) < 1e-10
        if metric in ('wall','assembly'):
            print(key, metric, 'median % change', round(median,3),
                  'faster pairs', sum(d < 0 for d in deltas))
smooth = load('continuous')
assert smooth['grid_change']['peak'] < 1e-10
assert len(smooth['grids']) == 2
for grid in smooth['grids']:
    assert all(c['rank'] == c['n'] and c['held'] < 1e-9 for c in grid['checks'])
for arm in arms:
    assert smooth['skew3750'][arm]['peak'] < smooth['smallskew3750'][arm]['peak'] / 20
print('All consistency checks passed')
