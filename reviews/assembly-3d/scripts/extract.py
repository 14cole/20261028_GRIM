"""Extract the small text exhibits from a complete study run."""
import csv
import json
from pathlib import Path

import numpy as np
from study import plans, read
from secondary import extra

root = Path(__file__).resolve().parents[1]
results = root / 'results'
checks = root / 'checks'
data = root / 'data'

# Select the same azimuth, elevation and polarization on all three grids.
# The last example is deliberately unresolved.
cases = [
    ('body', 'transfer_swept_none_taper', 150, 45, 15, 'HH'),
    ('singles', 'single_wing_none_flat', 300, 58, 30, 'VV'),
    ('upper', 'transfer_wing_near_straight', 750, 15, 0, 'HH'),
    ('upper', 'matched_wing_near_straight', 750, 15, 0, 'HH'),
    ('high', 'matched_wing_forward_straight', 1500, 205, 15, 'VV'),
]


def fields():
    models = plans()
    examples = []
    for job, model, mhz, az, el, pol in cases:
        names = models[model]
        target = model.split('_', 1)[1]
        assert target not in names
        item = dict(model=model, MHz=mhz, az=az, el=el, pol=pol, inputs=names, grids=[])
        for j in range(3):
            if job in ('body', 'singles'):
                values = read(j / 2, [mhz / 1000])
            else:
                values, _, _ = extra(job, j)
            with np.load(data / f'assembly_{j}_{job}.npz') as z:
                idx = np.flatnonzero(np.rint(z['freq'] * 1000) == mhz).item()
                recorded = z[model][az, el // 15, idx]
            def encode(vector):
                return [[float(x.real), float(x.imag)] for x in vector]
            def sample(key):
                return encode(values[key][az, el // 15, 0])
            item['grids'].append(dict(inputs={k: sample(k) for k in dict.fromkeys(names)},
                                      joint=sample(target), assembly=encode(recorded)))
        examples.append(item)
    (results / 'examples.json').write_text(json.dumps(examples, indent=1) + '\n')


def tables():
    with (results / 'table.csv').open() as src, (results / 'by_geometry.csv').open('w', newline='') as dst:
        rows = csv.DictReader(src)
        writer = csv.DictWriter(dst, rows.fieldnames, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            if r['group'] == 'family method panels inlet exhaust MHz' and r['window_below_peak_dB'] == '999':
                writer.writerow(r)
    with (checks / 'builds.csv').open('w', newline='') as dst:
        out = csv.writer(dst, lineterminator='\n')
        fields = ['model', 'samples', 'max_abs_field_error_m']
        out.writerow(['run', *fields, 'warning_count', 'note_count'])
        for path in [*sorted(checks.glob('bridge*.jsonl')), checks / 'fourth_compare.log']:
            for line in path.read_text().splitlines():
                obj = json.loads(line)
                out.writerow([path.stem, *(obj[k] for k in fields), len(obj['warnings']), len(obj['notes'])])


if __name__ == '__main__':
    fields()
    tables()
