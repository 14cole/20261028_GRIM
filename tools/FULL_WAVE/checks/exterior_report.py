"""Field comparisons on the shuffled shell, with two finer controls."""
import csv
from pathlib import Path

import numpy as np

from .baseline import SHARP
from .metrics import score
from .rocket_report import read


ROOT = Path('results')


def values(row):
    z = np.array(row['field'],float).view(complex)
    assert z.shape==(48,len(row['channels'])) and np.isfinite(z).all()
    return z


def compare(row,control):
    x,y = values(row),values(control)
    pol = [s for s in row['channels'] if s in control['channels']]
    def pick(z,w):
        return z[:,[w['channels'].index(k) for k in pol]]
    x,y = pick(x,row),pick(y,control)
    peak = abs(y).max()
    signed = 20*np.log10(np.maximum(abs(x),1.e-15*peak)/np.maximum(abs(y),1.e-15*peak))
    records = []
    for (i,j),d in np.ndenumerate(signed):
        records.append([row['body'],row['quality'],control['body'],control['quality'],
                        i//2*15,(11,38)[i%2],pol[j],int(abs(y[i,j])<.01*peak),
                        d,abs(x[i,j]-y[i,j]),abs(y[i,j])/peak])
    return score(x,y),records


def main():
    rows = read(ROOT/'exterior.jsonl')
    cpu, = {r['cpu'] for r in rows}
    assert len(rows)==13 and all(r['case']=='exterior_grid' and r['threads']==1
        and r['system']=='linux' and r['seed']==819 and r['ghz']==.83 for r in rows)
    data = {(r['body'],r['quality']):r for r in rows}
    assert len(data)==len(rows)
    for row in rows:
        if row['body']=='dense':
            assert row['rev']==SHARP and row['channels']==['VV','HH','HV']
        else:
            assert row['channels']==['VV','HH','VH','HV']
    earlier, = [r for r in read(ROOT/'order_external.jsonl') if (r['mode'],r['seed'],r['name'])
                ==('blocked',819,'shell')]
    for body,key in [('box','reference'),('shell','solution')]:
        np.testing.assert_allclose(data[body,'320']['field'],earlier[key],atol=1.e-12,rtol=1.e-10)
    out = ['# Rotated metal shell and solid box','',
        'The [shuffle check](ORDERING.md) found weak channels where a joined metal shell and '
        'its solid rectangular envelope gave different predictions. Repeat seed 819 with '
        'the same illumination, origin and 0.83 GHz frequency. Here the exterior is a '
        '129 mm cube. Rotation and translation apply to both bodies. No fields are realigned '
        'after solving. Nominally, a sealed PEC enclosure and its solid envelope have '
        'the same exterior scattering.','',
        f'Linux x64, {cpu}, one low-priority thread on a shared four-core quota, fresh '
        'processes, maximum resident MiB. Include mesh, assembly and solution in wall time. '
        'Compare within rows, with the same host-load caveat as the shuffle check. '
        'The setting 320 changes only the minimum. Tight uses the fine rule with a minimum '
        'of 9,200 and double precision. Dense uses the pinned external solver '
        f'`{SHARP}` on the single box. Its setting multiplies its automatic side length. '
        'Its last field uses receive H, transmit V in the code. Compare only channels '
        'present in both runs. A dense comparison covers three, an internal one covers four.','',
        'The pass band starts at −40 dB relative to the maximum over the selected channels. '
        'Complex is the maximum absolute difference divided by this same peak. '
        'Count values strictly above 3 dB. Both finer solutions can be wrong. '
        'All comparisons and timing records are recoverable from [complex fields](exterior.jsonl) '
        'and [sample differences](exterior_samples.csv).']
    detail = []
    for title,control in [('Against a box at each matching mesh setting',None),
                          ('Against the tight box',data['box','tight']),
                          ('Against the finest external solve',data['dense','.35'])]:
        out += ['',f'## {title}','',
            '| CAD | Setting | DOF | s | MiB | Alerts | Samples | In band | ≤1 dB | >3 | Max dB | Weak >3 | Weak max dB | Complex |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for row in rows:
            if (control is None and row['body']!='shell') or row is control:
                continue
            ref = control if control is not None else data['box',row['quality']]
            s,info = compare(row,ref)
            detail.extend(info)
            alerts = len(row['alerts']) if 'alerts' in row else '–'
            out.append(f"| {row['body']} | {row['quality']} | {row['dof']} | {row['seconds']:.4f} | "
                f"{row['peak_MiB']:.1f} | {alerts} | {s['looks']} | {s['above_floor']} | {s['pct_1dB']:.3f}% | "
                f"{s['over_3dB']} | {s['worst_dB']:.5g} | {s['weak_over_3dB']} | {s['weak_worst_dB']:.5g} | "
                f"{s['relative_complex_peak']:.6g} |")
    with (ROOT/'exterior_samples.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('body setting control control_setting az el pol weak signed_dB abs_diff_m normalized_ref'.split())
        w.writerows(dict.fromkeys(tuple(row) for row in detail))
    missed = [row for row in detail if row[:4]==['shell','320','box','320'] and abs(row[8])>3]
    out += ['','## Follow the coarse misses','',
        'Read the field magnitudes in meters at each failed coarse sample. The dense '
        'solver provides one cross channel. A dash denotes a missing direction of polarization.','',
        '| CAD | Setting | '+' | '.join(f'{r[4]}°, {r[5]}°, {r[6]}' for r in missed)+' |',
        '|:---|---:|'+'---:|'*len(missed)]
    for row in rows:
        x = values(row)
        def at(q):
            i = q[4]//15*2+int(q[5]==38)
            return f"{abs(x[i,row['channels'].index(q[6])]):.7g}" if q[6] in row['channels'] else '–'
        out += [f"| {row['body']} | {row['quality']} | "+' | '.join(at(q) for q in missed)+' |']
    out += ['','## Repeat in tools/FULL_WAVE','',
        'Use the comparison checkout prerequisites in [the dense baseline report](MATCHED.md). '
        'The external rows require GRIM and the named Git object.','',
        '~~~bash','(', 'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'for q in 320 survey standard fine tight; do',' for b in shell box; do',
        '  nice -n 19 python -m checks.exterior "$b" "$q" || exit',' done','done',
        'for q in 1 .5 .35; do',' nice -n 19 python -m checks.exterior dense "$q" || exit',
        'done',') >results/exterior.jsonl','python -m checks.exterior_report','~~~','']
    (ROOT/'EXTERIOR.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    main()
