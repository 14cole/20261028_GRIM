"""Aggregate occupancy, retaining the underlying profiles and all seeds in scores.csv."""
import csv
from collections import defaultdict
import numpy as np
from study import HERE, export


def summarize():
    data = defaultdict(list)
    with (HERE/'scores.csv').open() as src:
        for r in csv.DictReader(src):
            data[r["mode"], r["case"], r["method"]].append(r)
    table = []
    for (mode,case,method), items in data.items():
        record = dict(mode=mode, case=case, method=method, samples=len(items))
        def axis(name):
            return np.array([float(row[name]) for row in items if row[name]])
        for tag in ['outside_dB','main_dB','main_vs_ideal_dB','weak_dB','weak_vs_ideal_dB',
                    'width_x_mm','width_y_mm','holdout']:
            p = axis(tag)
            if not len(p):
                continue
            record[tag+'_median'] = np.nanmedian(p)
            if tag.endswith("vs_ideal_dB"):
                p = abs(p)
                record[tag+'_over1'] = sum(p>1)
                record[tag+'_over3'] = sum(p>3)
                record[tag+'_maxabs'] = max(p)
            elif tag == "outside_dB" or tag == "holdout":
                record[tag+'_worst'] = max(p)
                record[tag+'_best'] = min(p)
        table.append(record)
    export("summary.csv",table)
    for row in table:
        if row['method']=='equal':
            continue
        print(row['mode'], row['case'], row['method'], ' '.join(f"{row.get(col,float('nan')):.2f}"
              for col in ['outside_dB_median','outside_dB_worst','main_vs_ideal_dB_maxabs',
                          'weak_vs_ideal_dB_maxabs','width_x_mm_median','width_y_mm_median','holdout_median']))


if __name__=='__main__':
    summarize()
