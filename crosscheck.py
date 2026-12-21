"""Check the shared small case against the fixed G2D-0051 archive on the reference host."""
import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent
record = json.loads((here/'results'/'reduced.json').read_bytes())['skew3750']
modes = {'stock0':'base', 'compressedradial':'radial'}
checked = []
with (here.parent/'pilot'/'results'/'audit.csv').open(newline='') as stream:
    for previous in csv.DictReader(stream):
        if previous['key'] != 'skew750' or previous['method'] not in modes:
            continue
        arm = modes[previous['method']]
        assert previous['field_sha'] == record[arm]
        assert previous['mesh'] == record['mesh']
        assert previous['reference_sha'] == record['reference']
        assert float(previous['peak']) == record['comparison'][arm]['peak']
        for i, name in enumerate(('physical','equilibrated')):
            assert float(previous[name]) == max(a['audit'][arm][i] for a in record['audits'])
        checked.append(arm)
assert sorted(checked) == ['base','radial']
print('Both 3000-unknown arms reproduce archived mesh, fields, dense reference and maxima')
