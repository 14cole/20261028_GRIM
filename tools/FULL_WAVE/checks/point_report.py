"""Report each independently checked tip sweep, including cross-polar leakage."""
import csv
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path

import numpy as np

from .point_cases import CASES, MODES, ANGLES, SIDES, PANEL, STORE
from .rocket_report import read
from .metrics import score

ROOT = Path('results')
FIELDS = ROOT/'point_fields.csv'
MISSES = ROOT/'point_misses.csv'


def collect(rows):
    with FIELDS.open('w',encoding='ascii',newline='') as f:
        output = csv.writer(f,lineterminator='\n')
        output.writerow(['shape','mode','theta']+[f'{pol}_{c}_m' for pol in ('VV','HH','VH','HV') for c in ('re','im')])
        for (name,mode),r in rows.items():
            if r['case']=='refused':
                continue
            for tag in (['ghost','half'] if mode=='ghost' else [mode]):
                path = STORE/f'{name}-{tag}.npy'
                if tag!='half':
                    assert str(path)==r['path']
                a = np.load(path,allow_pickle=False)
                assert a.shape==(len(ANGLES),2 if mode=='ghost' else 4)
                for ang,v in zip(ANGLES,a):
                    output.writerow([name,tag,ang,*np.ascontiguousarray(v).view(float),*['']*(8-2*len(v))])


def restore():
    data = defaultdict(list)
    with FIELDS.open(encoding='ascii') as f:
        source = csv.reader(f)
        next(source)
        for name,mode,*v in source:
            data[name,mode].append([c for c in v if c])
    values = {}
    for key,v in data.items():
        a = np.asarray(v,float)
        np.testing.assert_array_equal(a[:,0],ANGLES)
        values[key] = np.ascontiguousarray(a[:,1:]).view(complex)
        assert np.isfinite(values[key]).all()
    return values


def write(store):
    records = read(ROOT/'point_cases.jsonl')
    rows = {(r['name'],r['mode']):r for r in records}
    assert len(rows)==len(records)
    assert set(rows)=={(n,m) for n in CASES for m in MODES}
    assert {r['system'] for r in records}=={'linux'}
    assert all(r['threads']==(1 if r['mode']=='ghost' else 4) for r in records)
    cpu, = {r['cpu'] for r in records}
    if store:
        collect(rows)
    values = restore()
    lines = ['# Isolated points before a symmetry cut','',
        f'Linux x64 on {cpu}, four-core quota. GHOST uses one worker and one BLAS '
        f'thread. Other cases use four of each. Compare GHOST {PANEL//2} and {PANEL} '
        'panels per wavelength, then compare every 3-D field to the finer GHOST result. '
        'Control time covers both resolutions. MiB is peak process RSS for each fresh process. '
        'No timing is a guarantee on another machine.','',
        f'Revolve each [piecewise linear profile](../checks/point_cases.py) with {SIDES} '
        'sides for the 3-D runs. The reference is circular. Sample VV and HH from 0° '
        'to 180° by 1° in a meridian. Cross gives the largest nominal null in meters. '
        'A single −40 dB cutoff uses the reference peak of both co-polarizations. '
        '[Every field](point_fields.csv) and [all differences over 1 dB](point_misses.csv) '
        'retain the weaker returns. ΔF is the maximum complex difference relative to peak.','',
        'The first two shapes informed the [choice of grading](TIPS.md). The other '
        'cases check those settings on other frequencies, shapes and materials. '
        'Auto keeps the public solver defaults. Triangles and graded use identical '
        'explicit size and factor choices on flat panels. Graded additionally sets '
        '`tip_refine=true`, including the surface fit limit at the tip. The angles '
        'are solved directly in these two cases. Tips counts isolated points, including '
        'a concave tip if it has the required angular deficit.','',
        '| Shape | GHz | Ω | Mode | Tips | Currents | s | MiB | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF | Cross m |',
        '|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    notes = []
    with MISSES.open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['shape','mode','theta','pol','signed_dB','weak','absolute_m'])
        for (n,m),r in rows.items():
            freq,z,_ = CASES[n]
            assert freq==r['ghz']
            intro = f'| {n} | {freq:g} | {z if z else "PEC"} | {m} | '
            cost = f"| {r['seconds']:.2f} | {r['peak_MiB']:.1f} |"
            if r['case']=='refused':
                notes.append(f"* {n}, {m} — {r['reason']}")
                lines.append(intro+'– | refused '+cost+' – |'*9)
                continue
            d = r.get('details',{})
            tips = d.get('tip_refinement',{}).get('count','–')
            if m=='graded':
                assert tips!='–'
            size = f"{d['dof']:,}" if d else '–'
            a = values[n,'half' if m=='ghost' else m]
            b = values[n,'ghost']
            leak = '–' if m=='ghost' else f'{abs(a[:,2:]).max():.3g}'
            a = a[:,:2]
            error = score(a,b)
            for key,x in error.items():
                np.testing.assert_allclose(r[key],x,rtol=1.e-11,atol=1.e-11)
            lines.append(intro+f"{tips} | {size} "+cost+f" {error['above_floor']} | "
                f"{error['pct_1dB']:.2f}% | {error['over_3dB']} | {error['worst_dB']:.4f} | "
                f"{b.size-error['above_floor']} | {error['weak_over_3dB']} | {error['weak_worst_dB']:.4f} | "
                f"{error['relative_complex_peak']:.4g} | {leak} |")
            notes.extend(f'* {n}, {m} — {s}' for s in d.get('alerts',[]))
            peak = abs(b).max()
            delta = 20*np.log10(np.maximum(abs(a),1.e-15*peak)/np.maximum(abs(b),1.e-15*peak))
            for i,j in np.argwhere(abs(delta)>1.):
                w.writerow([n,m,ANGLES[i],('VV','HH')[j],delta[i,j],int(abs(b[i,j])<.01*peak),abs(a[i,j]-b[i,j])])
    lines += ['','## Alerts and refusals','',*(notes or ['None.']),'','## Repeat in tools/FULL_WAVE','',
              'Keep the checkout with GHOST. For archived fields run just the last command without `--collect`.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4',
              '(', 'for name in '+' '.join(CASES)+'; do',
              '  OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.point_cases "$name" ghost || exit',
              '  for method in auto triangles graded; do',
              '    python -m checks.point_cases "$name" "$method" || exit',
              '  done','done',') >results/point_cases.jsonl','python -m checks.point_report --collect','~~~','']
    (ROOT/'POINTS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
