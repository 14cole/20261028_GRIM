"""Recalculate timing medians, ranges and phase-preserving field differences."""
import json
from pathlib import Path
from statistics import median
import numpy as np

base=Path(__file__).resolve().parent
res=base/'results'
report={}
for case in ('held','airfoil'):
    route={}
    ref=np.load(res/f'{case}-1-64.npz')
    for rows in (64,8):
        trials=[]
        for i in range(1,5):
            file=res/f'{case}-{i}-{rows}.json'
            if not file.exists():continue
            raw=json.loads(file.read_text())
            assert raw['quality_gate']['passed']
            with np.load(file.with_suffix('.npz')) as f:
                np.testing.assert_array_equal(ref['angles'],f['angles'])
                differences={p:float(max(abs(f[p]-ref[p]))/max(abs(ref[p]))) for p in ('TE','TM')}
            trials.append(dict(wall=raw['wall_s'],cpu=raw['cpu_s'],peak_MiB=raw['peak_MiB'],
                         pol_discrepancy=differences,residual=raw['residual_norm_max']))
        assert len(trials)==2
        tr=json.loads((res/f'{case}-trace-{rows}.json').read_text())
        work=paid=ncalls=0
        for shape,n in tr['shape_counts'].items():
            c,t,q=map(int,shape.split('x'))
            work+=n*c*t*q
            paid+=n*c*((t+rows-1)//rows)*rows*q
            ncalls+=n
        route[rows]={'trials':trials, 'wall_median':median(t['wall'] for t in trials),
          'cpu_median':median(t['cpu'] for t in trials), 'rss_median_MiB':median(t['peak_MiB'] for t in trials),
          'moment_cpu_s_traced':tr['moment_cpu_s'],'calls':ncalls,'padded_over_physical_values':paid/work,
          'backend':tr['linear_backend'],'unknowns':tr['dense_largest_system'],'panels':tr['panel_count']}
    report[case]=route
(base/'summary.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
