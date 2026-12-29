"""Re-run every route with >0.1 dB error and capture the worst look's 2-D slice."""
import csv
from tempfile import TemporaryDirectory
import warnings

from chains import calc, FORMATS, OUT, save

with (OUT/'chains.csv').open() as f:
    rows = list(csv.DictReader(f))
details = []
print(len(rows),'chains',sum(len(r['chain'].split()) for r in rows),'steps')
with TemporaryDirectory() as folder, warnings.catch_warnings():
    warnings.simplefilter('ignore')
    for fmt in FORMATS:
        group = [r for r in rows if r['format']==fmt]
        print(fmt,'n',len(group),'errors over 0.1, 1, 3, 5 dB',
              [sum(float(r['max_dB'])>t for r in group) for t in (.1,1,3,5)],
              'phase errors over 0.1 deg',sum(float(r['max_deg'])>.1 for r in group))
        for row in group:
            if float(row['max_dB']) <= .1:
                continue
            looks = []
            repeated = calc(int(row['case']),folder,looks)
            assert repeated['max_dB'] == row['max_dB'] and looks
            assert row['lost_negative']
            details.extend(looks)
save('failures.csv',details)
