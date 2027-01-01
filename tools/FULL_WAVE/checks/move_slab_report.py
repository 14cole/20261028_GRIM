"""Verify phase, alias counts and translations from the stored complex samples."""
from collections import Counter
from pathlib import Path
import csv

import numpy as np

from .move_slab import AZ,EL,OFFSETS,control,score
from .rocket_report import read


def write():
    root = Path('results')
    old = read(root/'moved_center.jsonl')
    new = read(root/'moved_probes.jsonl')
    cpu, = {r['cpu'] for r in old+new}
    assert [r['mm'] for r in old]==OFFSETS
    assert [(r['mm'],r['source']) for r in new]==[(m,s) for m in OFFSETS for s in ('call','axis')]
    assert all(r['system']=='linux' and r['threads']==1 and r['verify'] and r['cells']==6 for r in old+new)
    rows = []
    totals = {source:Counter() for source in ['center','call','axis']}
    pairs = {(r['mm'],r['source']):np.array(r['field']).view(complex) for r in new}
    differences = [abs(pairs[m,'call']-pairs[m,'axis']).max() for m in OFFSETS]
    with (root/'moved_errors.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['source','offset_mm','azimuth','elevation','channel','signed_dB',
                    'computed_m','control_m','complex_difference_m'])
        for index,r in enumerate(old+new):
            source = 'center' if index<len(old) else r['source']
            m = r['mm']
            x = np.array(r['field']).view(complex)
            y = control(m)
            assert x.shape==y.shape
            s = score(x[:,:2],y[:,:2])
            np.testing.assert_allclose(s['relative_complex_peak'],r['error']['relative_complex_peak'])
            assert s['above_floor']==s['looks']==32
            co = abs(x[:,:2])
            with np.errstate(divide='ignore'):
                db = 20.*np.log10(co/abs(y[:,:2]))
            for (i,j),change in np.ndenumerate(db):
                a,b = divmod(i,len(EL))
                w.writerow([source,m,AZ[a],EL[b],('VV','HH')[j],change,
                            co[i,j],abs(y[i,j]),abs(x[i,j]-y[i,j])])
            d = r['details']
            worst = f'{abs(db).max():.5f}' if co.min() else '∞'
            one = int((abs(db)<=1.).sum())
            three = int((abs(db)>3.).sum())
            totals[source].update(samples=db.size,one=one,three=three,
                                  null=bool(co.max()==0.),quiet=not d['alerts'])
            rows.append(f"| {source} | {m:g} | {r['elapsed']:.4f} | {r['peak_MiB']:.1f} | "
                        f"{len(d['alerts'])} | {one} | {three} | {worst} | "
                        f"{s['relative_complex_peak']:.5g} |")
    lines = ['# Translating a narrow band through a fixed grid','',
        'Keep the geometry, two grids, frequency, angles and combined constitutive law of the '
        '[thin-band test](SUBCELL.md). Translate only the middle layer along z. Multiply the '
        'control field by exp(2j k z sin e), including its phase. The comparator still uses '
        'sharp jumps at the two faces of the explicit layer. Score all co-polar amplitudes. '
        'Every reference sample is above the −40 dB floor. Infinite error means exact zero '
        'against a nonzero control. [Every sample](moved_errors.csv).','',
        'Center uses the original Python function sampling with zero-contrast alerts. Call '
        'passes the same function to the adaptive probes. Axis uses the linear profile with '
        'both transitions specified. No volume extrapolation. [Center records](moved_center.jsonl) '
        'and [current records](moved_probes.jsonl).','',
        '| Method | Samples | ≤1 dB | >3 dB | Zero runs | Runs without alerts |',
        '|:---|---:|---:|---:|---:|---:|']
    for src,cnt in totals.items():
        lines.append(f"| {src} | {cnt['samples']} | {cnt['one']} | {cnt['three']} | "
                     f"{cnt['null']} | {cnt['quiet']} |")
    lines += ['',f'The largest complex difference between call and axis across all '
        f'channels is {max(differences):.4g} m. These tests exercise one profile and its '
        'translations. An arbitrary callable can still conceal changes between probes. '
        'Inspect the complex differences even where dB agreement is good.','',
        f'Linux x64, {cpu}, one low-priority worker on a shared four-core quota. '
        'Time the public solve including verification. Peak process MiB includes inputs. '
        'Complex is the largest absolute co-polar error divided by control peak amplitude.','',
        '| Input | mm | s | MiB | Alerts | ≤1 dB | >3 dB | Worst dB | Complex |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|',*rows,'','## Repeat in tools/FULL_WAVE','',
        'Use `fced235` for the first loop, the revision containing this report for the second '
        'and for scoring. Restore each set of records to the corresponding path.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'offsets="'+' '.join(f'{v:g}' for v in OFFSETS)+'"',
        'for mm in $offsets; do',
        '  nice -n 19 python -m checks.move_slab call "$mm" --verify || exit',
        'done >results/moved_center.jsonl',
        'for mm in $offsets; do','  for source in call axis; do',
        '    nice -n 19 python -m checks.move_slab "$source" "$mm" --verify || exit',
        '  done','done >results/moved_probes.jsonl','python -m checks.move_slab_report','~~~','']
    (root/'MOVED.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
