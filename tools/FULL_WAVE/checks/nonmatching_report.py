"""Rebuild measurements of recoverable and refused contact geometry."""
from argparse import ArgumentParser
from pathlib import Path

from .nonmatching import CASES,MODES,REJECT
from .rocket_report import read


ROOT = Path('results')


def correct(row):
    if not row['valid']:
        return row['case']=='refused'
    return (row['case']=='union' and row['all_closed'] and row['contacts']==0
            and row['components']==1+int(row['name']=='gap')
            and max(row[k] for k in ('area_error','volume_error','cell_error'))<1.e-9)


def write(canonical=False):
    keys = ['raw','regular','recovered']+(['canonical'] if canonical else [])
    groups = {key:read(ROOT/f'nonmatching_{key}.jsonl') for key in keys}
    cpu, = {q['cpu'] for group in groups.values() for q in group}
    out = ['# PEC where only part of a contact matches','',
           'Every box has exact integer or decimal corner coordinates before a 27 mm scale '
           'and a translation. Rotate the odd seeds, retain axis alignment otherwise. '
           'The original units, box lists and transforms are in [the driver](../checks/nonmatching.py). '
           'Ordered uses consecutive solids. Labeled shuffles and reverses individual triangles, '
           'retaining block IDs. Mixed uses the same shuffles anonymously.','',
           'Compute the reference by slicing along each distinct Cartesian coordinate in the '
           'original box lists. Integrate the union volume by summing occupied cells and its '
           'surface area by summing jumps in the occupation indicator on each axis. '
           'For acceptance, test closure and residual intersections, require one connected '
           'exterior except in the gap case and compare winding to occupation at every cell '
           'center. Relative volume, relative area and absolute winding errors must each '
           'be below 1e−9. For invalid geometry require a refusal.','',
           f'Linux x64 on {cpu}, one low-priority worker on a shared four-core quota. '
           'Seconds sum geometry and checks after construction of each test, peak RSS in MiB '
           'includes previous cases in that process. A geometry success gives no bound '
           'on the resulting field error.','',
           'Raw uses the earlier contact recovery. Regular also splits at edges with more '
           'than two incident triangles and checks each group for closure. Recovered also '
           'allows another ordinary solid union after discarding paired internal faces. '
           'Canonical, when present, additionally stabilizes the order of overlapping solids.','',
           '| Test | Mode | Valid | Refused valid | Wrong accepted | Invalid | Refused invalid | '
           'Max area | Max volume | Max winding | s | MiB |',
           '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key,group in groups.items():
        assert len(group)==len(CASES)*len(MODES)*4
        assert all(r['system']=='linux' and r['threads']==1 for r in group)
        for mode in MODES+['all']:
            rows = [r for r in group if mode=='all' or r['mode']==mode]
            bad = [r for r in rows if not r['valid']]
            good = [r for r in rows if r['valid']]
            accepted = [r for r in good if r['case']=='union']
            refused = sum(correct(r) for r in bad)
            assert all(q['valid']==(q['name'] not in REJECT) for q in rows)
            assert refused==len(bad)
            if key in ('recovered','canonical'):
                assert len(accepted)==len(good)
            wrong = sum(not correct(r) for r in accepted)
            assert wrong==0
            z = [max(q[s] for q in accepted) for s in ['area_error','volume_error','cell_error']]
            out.append(f"| [{key}](nonmatching_{key}.jsonl) | {mode} | {len(good)} | {len(good)-len(accepted)} | "
                       f"{wrong} | {len(bad)} | {refused} | {z[0]:.5g} | {z[1]:.5g} | {z[2]:.5g} | "
                       f"{sum(q['seconds'] for q in rows):.4f} | {max(q['peak_MiB'] for q in rows):.2f} |")
    out += ['','## Mixed triangles by input','',
            'Each entry counts correct outcomes among four seeds. No numerical union is expected '
            'for an invalid input. The narrow notch is 2.7 μm and the open gap is 27 μm. '
            'This checks only the geometric preprocessing.','',
            '| Input | Valid | '+' | '.join(keys)+' |','|:---|:---|'+'---:|'*len(keys)]
    for name in CASES:
        line = f"| {name} | {'no' if name in REJECT else 'yes'} |"
        for group in groups.values():
            subset = [r for r in group if r['name']==name and r['mode']=='mixed']
            assert {r['seed'] for r in subset}=={208,209,210,211}
            line += f' {sum(correct(q) for q in subset)} |'
        out.append(line)
    out += ['','## Repeat in tools/FULL_WAVE','',
            'Use `d7e5074` for raw. '+('Use the pre-canonical solver for regular and recovered. ' if canonical else '')+
            'Carry the records to the reporting checkout.','',
            '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for key in keys:
        extra = ' --regular-only' if key=='regular' else ''
        out.append(f'nice -n 19 python -m checks.nonmatching{extra} >results/nonmatching_{key}.jsonl')
    out += ['python -m checks.nonmatching_report'+(' --canonical' if canonical else ''),'~~~','']
    (ROOT/'NONMATCHING.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--canonical',action='store_true')
    write(**vars(p.parse_args()))
