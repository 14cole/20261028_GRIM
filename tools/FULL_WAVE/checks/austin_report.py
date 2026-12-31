"""Score pinned UT Austin simulations against measurements as a second control."""
from functools import lru_cache
from pathlib import Path
import csv
import json
import sys

import numpy as np

from .austin import compare,tables,REV
from .rocket_report import read


@lru_cache(None)
def controls(name,band):
    result = {}
    for freq,(az,t) in tables(name,band).items():
        if 'ref' in t:
            for key in sorted(set(t)-{'ref'}):
                value = 10.**(t['ref']/20)/np.sqrt(4*np.pi)
                result[freq,key] = compare(value,az,t[key])
    return result


def main(files):
    rows = [(Path(path).stem.removeprefix('austin_'),r) for path in files for r in read(path)]
    platforms = {(r['cpu'],r['threads'],r['system']) for _,r in rows}
    if len(platforms)!=1 or any(r['revision']!=REV for _,r in rows):
        raise ValueError("Use the same platform, thread count and Austin data version")
    cpu,threads,os = platforms.pop()
    control = {}
    with Path('results/AUSTIN.md').open('w',encoding='utf-8') as out, \
            Path('results/austin_misses.csv').open('w',newline='') as csvfile:
        w = csv.writer(csvfile,lineterminator='\n')
        w.writerow(['run','case','GHz','control','az_deg','channel','run_minus_control_dB','below_minus40'])
        def line(t=''):
            print(t,file=out)
        def heading():
            line('| Run | Target | GHz | Versus | Through floor | Within 1 dB | >3 dB | Worst dB | Az, channel | Weak | Weak >3 | Weak worst dB |')
            line('|:---|:---|---:|:---|---:|---:|---:|---:|:---|---:|---:|---:|')
        def summary(tag,name,freq,source,d):
            line(f"| {tag} | {name} | {freq:g} | {source} | {d['above_floor']} | {d['pct_1dB']:.2f}% "
                 f"| {d['over_3dB']} | {d['worst_dB']:.3f} | {d['worst_az']:g}° {d['channel']} | "
                 f"{d['looks']-d['above_floor']} | {d['weak_over_3dB']} | {d['weak_worst_dB']:.3f} |")
            for az,ch,delta,weak in d['over_3dB_samples']:
                w.writerow([tag,name,f'{freq:g}',source,az,ch,delta,int(weak)])
        line('# Austin RCS Benchmark Suite')
        line()
        line('Compare against the [University of Texas at Austin data](https://github.com/UTAustinCEMGroup/'
             f'AustinCEMBenchmarks/tree/{REV}/Austin-RCS-Benchmarks) on native half-degree azimuths. '
             'The source labeled ref is the benchmark computation. meas and meas.m1 are measurements '
             'on the same nominal target. The larger meas.m2 model is excluded. Frequencies must match '
             'exactly. Compare absolute magnitudes, without clipping, gain fitting or angular shifts. '
             'No phase or cross-polarization reference is supplied here.')
        line()
        line('Each entry counts both VV and HH relative to the joint peak of the named comparison data. '
             'The weak set is more than 40 dB below that peak. See [every miss over 3 dB](austin_misses.csv). '
             'An empty weak set has zero reported weak error. A difference from measurement can include errors '
             'in geometry, material data or the experiment. Agreement with a second calculation alone cannot '
             'establish accuracy.')
        line()
        line('## FULL_WAVE against each data source')
        line()
        heading()
        for tag,r in rows:
            name,freq = r['name'],r['ghz']
            for source,d in sorted(r.get('scores',{}).items(),reverse=True):
                summary(tag,name,freq,source,d)
                if source!='ref':
                    base = controls(name,r['band']).get((freq,source))
                    if base:
                        control[name,freq,source] = base
        line()
        line('## Benchmark computation against measurement')
        line()
        line('This comparison uses the same rule, with measurement as the denominator. It runs independently '
             'of FULL_WAVE. Problems without both kinds of data at the same frequency have no row.')
        line()
        heading()
        for (name,freq,source),d in sorted(control.items()):
            summary('UT ref',name,freq,source,d)
        line()
        line('## Resources and warnings')
        line()
        line(f'{os.capitalize()} x64 on {cpu}, {threads} threads. Each command starts a new process. Wall '
             'time includes geometry construction and the full sweep. Peak memory is process high water. '
             'Adjacent short tests can contend for CPU. The table above gives the errors for each run.')
        line()
        line('| Run | Target | GHz | Currents | s | MiB | Warning or refusal |')
        line('|:---|:---|---:|---:|---:|---:|:---|')
        for tag,r in rows:
            if r['case'] not in ('Austin','refused'):
                raise ValueError('Expected a field result or refusal')
            info = r.get('details',{})
            notes = r.get('reason',' / '.join(info.get('alerts',[])))
            line(f"| {tag} | {r['name']} | {r['ghz']:g} | {info.get('dof','–')} | {r['seconds']:.2f} | "
                 f"{r['peak_MiB']:.1f} | {notes or '–'} |")
        line()
        line('## Reproduce')
        line()
        line('From tools/FULL_WAVE with thread counts set as in README.md. Network access is only needed for '
             'the initial download. Run these commands in Bash. Each group overwrites its own result file.')
        line()
        line('```bash')
        line('python -m checks.austin_download --descriptions')
        for filename in files:
            seen = set()
            for r in read(filename):
                options = json.dumps(r['options'],sort_keys=True,separators=(',',':'))
                cmd = f"python -m checks.austin {r['name']} --band {r['band']} --options '{options}'"
                if cmd not in seen:
                    line(f"{cmd} {'>>' if seen else '>'} {filename}")
                    seen.add(cmd)
        line('python -m checks.austin_report '+' '.join(files))
        line('```')


if __name__=='__main__':
    main(sys.argv[1:] or ['results/austin_low.jsonl'])
