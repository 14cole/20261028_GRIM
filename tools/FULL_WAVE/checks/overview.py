"""Audit a table produced by checks.family. No look averaging before thresholds."""
import json
from pathlib import Path
import sys


def summarize(path):
    rows = [json.loads(line) for line in Path(path).read_text().splitlines()]
    if not rows or any(r['case'] not in ('production','baseline') for r in rows):
        raise ValueError("A family member failed or has no field")
    def total(key):
        return sum(r[key] for r in rows)
    count = total('above_floor')
    passed = sum(round(r['pct_1dB']*r['above_floor']/100) for r in rows)
    worst = max(rows,key=lambda r:r['worst_dB'])
    if 'worst_az' not in worst:
        import numpy as np
        idx,ch = divmod(worst['index'],2)
        with np.load(Path('scratch/fixtures')/(worst['name']+'.npz')) as data:
            worst.update(worst_az=float(data['az'][idx]),worst_el=float(data['el'][idx]),
                         channel=['VV','HH'][ch])
    return dict(file=str(path),cases=len(rows),samples=total('looks'),above=count,within=passed,
                pct=100*passed/count,over=total('over_3dB'),weak_over=total('weak_over_3dB'),
                worst_dB=worst['worst_dB'],weak_dB=max(r['weak_worst_dB'] for r in rows),
                case=worst['name'],ghz=worst['ghz'],az=worst['worst_az'],el=worst['worst_el'],
                channel=worst['channel'],cpu=worst['cpu'],threads=worst['threads'],
                seconds=total('seconds'),peak_MiB=max(r['peak_MiB'] for r in rows))


if __name__=='__main__':
    for file in sys.argv[1:]:
        print(json.dumps(summarize(file)))
