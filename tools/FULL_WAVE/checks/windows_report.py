"""Reconstruct compact process records from the Windows comparison job."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path
import re

import numpy as np

from .audit import compare,independent,require,RESULTS as ROOT
from .windows_sweeps import sequence,reference,linux,decode,key,SHARP,external_limit


def parse(lines,tasks):
    rows,blocks = [],{}
    for line in lines:
        if m:=re.search(r'\bFW_CASE (\{.*\})\s*$',line):
            rows.append(json.loads(m[1]))
        elif m:=re.search(r'\bFW_DATA ([\w.-]+) (\d+) ([A-Za-z0-9+/=]+)\s*$',line):
            k = m[1],int(m[2])
            require(k not in blocks,'Duplicate field packet')
            blocks[k] = m[3]
    require([r['tag'] for r in rows]==[key(*t) for t in tasks],'Missing or reordered timing entries')
    fields = {}
    for r in rows:
        if r['case'] in ('plan','refused'):
            continue
        tag = r['tag']
        fields[tag] = decode(''.join(blocks.pop((tag,j)) for j in range(r['blocks'])))
    require(not blocks,'Extra field blocks in Windows log')
    return rows,fields


def assert_score(record,actual):
    for k,v in actual.items():
        np.testing.assert_allclose(record[k],v,rtol=1.e-9,atol=2.e-10)


def run(source,run_id,version,repeat,four=False):
    first = not (repeat or four)
    tasks = sequence(first,four)
    prefix = 'windows_four' if four else 'windows_repeat' if repeat else 'windows'
    data = ROOT/(prefix+'_sweeps.jsonl')
    fields = ROOT/(prefix+'_fields.npz')
    misses = ROOT/(prefix+'_misses.csv')
    option = ' --four' if four else ' --repeat' if repeat else ''
    replay = ' --four' if four else '' if repeat else ' --first'
    if source:
        require(run_id and version,'Supply the Actions run and commit')
        rows,x = parse(source.read_text(encoding='utf8').splitlines(),tasks)
        for r in rows:
            r.update(version=version,run_id=run_id)
    else:
        rows = [json.loads(l) for l in data.read_text(encoding='utf8').splitlines()]
        with np.load(fields) as f:
            x = {k:f[k] for k in f.files}
        version, = {r['version'] for r in rows}
        run_id, = {r['run_id'] for r in rows}
    require([r['tag'] for r in rows]==[key(*t) for t in tasks],'Incomplete Windows timings')
    cpu, = {r['cpu'] for r in rows}
    threads, = {r['threads'] for r in rows}
    observed = rows[0]
    require(threads==4 and all(r['system']=='win32' for r in rows),'Unexpected platform')
    details,errors,hosts,omitted,match = [],[],[],[],[]
    tests = {}
    for r,(method,g) in zip(rows,tasks,strict=True):
        label = r['tag']
        require((r['method'],r['ghz'])==(method,g),'Wrong setting')
        external = method.startswith('sharp')
        if external:
            require(r['revision']==SHARP,'Different external version')
            cap = external_limit(r['total_bytes'],r['available_bytes'],first=first,four=four)
            np.testing.assert_allclose(r['limit_GiB'],cap)
            if label in x:
                require(r['estimate_GiB']<=cap,'Exceeded the external guard')
        elif label in x:
            require(r['loaded'],'Loader test missing')
        if label not in x:
            require(r['case'] in ('refused','plan'),'Missing Windows field')
            reason = r.get('reason')
            if not reason:
                reason = (f"Estimate {r['estimate_GiB']:.3f} GiB exceeded "
                          f"the {r['limit_GiB']:.3f} GiB guard.")
            omitted.append(f"* {label} took {r['seconds']:.3f} s and "
                           f"{r['peak_MiB']:.1f} MiB before stopping. {reason}")
            continue
        u = x[label]
        require(u.shape==(360,3 if external else 4),'Wrong Windows cut size')
        test = tests[label] = {}
        for name,v in reference(method,g).items():
            s = independent(u,v)
            assert_score(r['scores'][name],s)
            test[name] = s
            errors.append(f"| {label} | {name} | {s['above_floor']} | {s['pct_1dB']:.3f} | "
                          f"{s['over_3dB']} | {s['worst_dB']:.5g} | {s['weak_over_3dB']} | "
                          f"{s['weak_worst_dB']:.5g} | {s['relative_complex_peak']:.5g} | {s['cross_m']:.5g} |")
        base = linux(method,g)
        s = independent(u,base)
        assert_score(r['linux'],s)
        require(base.shape==u.shape,'Different polarization count in Linux record')
        change = abs(u-base)
        i,j = np.unravel_index(np.argmax(change),change.shape)
        hosts.append(f"| {label} | {s['worst_dB']:.6g} | {s['weak_worst_dB']:.6g} | "
                     f"{s['relative_complex_peak']:.6g} | {change.max():.5g} | {i} | "
                     f"{('VV','HH','VH','HV')[j]} |")
        residual = f"{r['residual']:.4g}" if r.get('residual') is not None else '–'
        alerts = '–' if external else str(len(r['warnings']))
        details.append(f"| {label} | {r['dof']:,} | {r['seconds']:.3f} | {r['process_s']:.3f} | "
                       f"{r['peak_MiB']:.1f} | {residual} | {alerts} |")
    by = {r['tag']:r for r in rows}
    for r in rows:
        label = r['tag']
        tag = 'sharpSkin' if r['method']=='skin' else 'sharp'
        ref = key(tag,r['ghz'])
        if label not in tests or r['method'].startswith('sharp') or ref not in tests:
            continue
        passed = all(compare(q,tests[ref][name]) for name,q in tests[label].items())
        other = by[ref]
        ratio = (f"{other['seconds']/r['seconds']:.2f}× | "
                 f"{other['peak_MiB']/r['peak_MiB']:.2f}×") if passed else '– | –'
        match.append(f"| {label} | {ref} | {'Yes' if passed else 'No'} | {ratio} |")
    if source:
        data.write_text(''.join(json.dumps(r,allow_nan=False)+'\n' for r in rows),encoding='utf8')
        np.savez_compressed(fields,**x)
    with misses.open('w',encoding='ascii',newline='') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow(['case','control','azimuth_deg','channel','weak','signed_dB','error_m'])
        for r in rows:
            name = r['tag']
            if name not in x:
                continue
            for side,v in reference(r['method'],r['ghz']).items():
                a,b = x[name][:,:2],v[:,:2]
                peak = abs(b).max()
                db = 20*np.log10(np.maximum(abs(a),1.e-15*peak)/np.maximum(abs(b),1.e-15*peak))
                for i,j in np.argwhere(abs(db)>1.):
                    w.writerow([name,side,i,('VV','HH')[j],int(abs(b[i,j])<.01*peak),db[i,j],abs(a[i,j]-b[i,j])])


# The printed log contains only computed fields and public process metrics.
    lines = [
        '# Windows '+('4 GHz trial' if four else 'reverse order trial' if repeat else 'comparison on a single runner'),'',
        f'[Windows Server 2022 x64, Actions run {run_id}](https://github.com/14cole/20261028_GRIM/actions/runs/{run_id})',
        f'at `{version}`, Python 3.11,',
        f"NumPy {observed['numpy']}, SciPy {observed['scipy']}. {cpu},",
        f"{observed['logical_cpus']} logical CPUs, {observed['total_bytes']/2**30:.2f} GiB,",
        f'{threads} threads. Each row is one fresh process on this runner.',
        'Wall and process seconds include mesh preparation, assembly, solve and',
        'evaluation. Peak is process peak working set. Only the external skin',
        'timer includes its NumPy file export. All returned public grids',
        'round-trip through `RcsGrid.load` after timing.',
        '',
        'The same 100 in GRIM assembly, 360 one-degree looks at elevation zero.',
        'Suffix in GHz. Sharp is the dense solver at',
        f'`{SHARP}`. See [SHARP](SHARP.md),',
        '[CURRENT](CURRENT.md), [LOADED](LOADED.md) and [INTERMEDIATE](INTERMEDIATE.md)',
        'for the controls and exact settings. Skin and sharpSkin have the',
        f'same impedance. The other rows are PEC. See [records]({data.name})',
        'for options, estimates, warnings and counters. Timings are single samples.',
        '',
        '| Setting | Unknowns | Wall s | CPU s | Peak MiB | Residual | Alerts |',
        '|---|---:|---:|---:|---:|---:|---:|',*details,'',
        *omitted,'',
        '## Comparisons with both controls','',
        'For each control, the band covers co-polar returns down to 40 dB below',
        'its peak. The weaker returns are scored separately. Complex error is',
        'the largest co-polar field difference divided by the control peak.',
        f'Cross is peak cross-polar amplitude. See [all misses]({misses.name})',
        'for every absolute dB error above one, including weak looks. Both',
        'controls are numerical estimates. Agreement cannot certify truth.',
        '',
        '| Setting | Control | Band | Within 1 dB % | Over 3 | Worst dB | Weak over 3 | Weak worst dB | Complex | Cross m |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|',*errors,'',
        'Report speed and memory ratios only where the fraction within 1 dB,',
        'worst strong and weak errors, strong and weak counts over 3 dB and',
        'relative complex error all match or improve on Sharp on **both** controls.',
        '',
        '| Setting | Compared with | Matched | Wall ratio | Peak ratio |',
        '|---|---|---|---:|---:|',*match,'',
        '## Cross-platform repeatability','',
        'Differences from the stored Linux grids of the same settings. Last',
        'three columns locate the largest complex field change over all channels.',
        '',
        '| Setting | Worst dB | Weak dB | Complex | Change m | Azimuth deg | Channel |',
        '|---|---:|---:|---:|---:|---:|---|',*hosts,'',
        '## Repeat','',
        'Use the assembly-times job of `.github/workflows/full-wave-windows.yml`.',
        f'Replay with `python -m checks.windows_sweeps{replay}` with the pinned comparison',
        'object available locally. Save just lines starting with `FW_CASE` or',
        '`FW_DATA` from the timing step to `scratch/runner.log` in UTF-8.',
        'To collect a new job, substitute its run number and commit below.',
        f'To score the [retained fields]({fields.name}) offline, use only the last command.',
        '',
        '```sh',
        f'python -m checks.windows_report{option} --source scratch/runner.log --run-id {run_id} --version {version}',
        f'python -m checks.windows_report{option}',
        '```','',
    ]
    (ROOT/(prefix.upper()+'.md')).write_text('\n'.join(lines),encoding='utf8')
    print('\n'.join([*details,*omitted,*match]))


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--source',type=Path)
    p.add_argument('--run-id',type=int)
    p.add_argument('--version')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--repeat',action='store_true')
    mode.add_argument('--four',action='store_true')
    a = p.parse_args()
    run(a.source,a.run_id,a.version,a.repeat,a.four)
