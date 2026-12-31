"""Reproduce the two release controls and rescore the end-to-end runs."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json

import numpy as np

from .large_pec import collect,load
from .matched_report import restore
from .rocket_report import read
from .rocket_suite import detail

ROOT = Path('results')
CONTROL = 'release_controls.csv'
PLATFORMS = 'release_platforms.csv'


def read_grid(sources):
    """Keep only the metrics printed by the two tests. Never store a whole runner log."""
    result = []
    for i,source in enumerate(sources):
        with Path(source).open(encoding='utf8') as f:
            # The Windows runner may put a test description before the marker.
            rows = [json.loads(line.split('FULL_WAVE grid ',1)[1]) for line in f
                    if 'FULL_WAVE grid {' in line]
        assert [r['medium'] for r in rows]==['pec','loaded']
        assert all(r['case']=='platform' and r['system']=='win32' and r['save'] is None for r in rows)
        assert rows[0]['cpu']==rows[1]['cpu']
        result.extend(dict(row,run=i+1) for row in rows)
    with (ROOT/'platform_windows.jsonl').open('w',encoding='ascii') as f:
        for r in result:
            print(json.dumps(r,allow_nan=False),file=f)


def control_values():
    vals = read(ROOT/'release_direct.jsonl')
    assert all(q['control'] and q['method']=='dense' for q in vals)
    assert [d['medium'] for d in vals]==['pec','loaded']
    return {q['medium']:q for q in vals}


def checks(files,store):
    direct = control_values()
    old = read(ROOT/'release_linux.jsonl')
    lines = read(ROOT/'release_trace.jsonl')
    linux = [r for file in files for r in read(file)]
    windows = read(ROOT/'platform_windows.jsonl')
    hosts = {r['run']:r['cpu'] for r in windows}
    machines = ' and '.join(f"Windows {i} on {name}" for i,name in hosts.items())
    assert all(r['threads']==4 for r in [*linux,*windows,*old])
    assert all(r['threads']==1 for r in direct.values())
    assert all(r['cpu']==old[0]['cpu'] for r in [*direct.values(),*linux,*old])
    assert {r['medium'] for r in windows}==set(direct)
    if store:
        collect({Path(r['save']).stem:r for r in linux},PLATFORMS)
    legacy = dict(pec=restore()[1.5,'fins'],loaded=load('loaded-dense-rocket-1.5','cut_fields.csv'))
    fine = dict(pec=restore()[1.5,'reference'])
    with (ROOT/'loaded_fields.csv').open(encoding='ascii') as f:
        fine['loaded'] = np.array([r[2:] for r in csv.reader(f) if r[0]=='highRim'],float).view(complex)
    assert fine['loaded'].shape==(360,4)
    out = ['# Complete Windows and Linux field grids','',
           'Read the GRIM assembly rocket STL, scale to 100 inches and remesh at 1.5 GHz. '
           'Solve 360 equatorial looks, save a temporary `.grim` and load with `RcsGrid.load`. '
           'Check the four ordered channels, all complex values, raw_field domain, axes and '
           'converted power. Check scratch cleanup and the maximum absolute cross-polarized '
           'leakage in meters. Compare VV and HH with a joint −40 dB floor.','',
           '## Reproducing the original failure','',
           'Quicksort can choose different orders for equal edge priorities. The first '
           'different decision occurred in the independent set of short edges after splitting. '
           'Different surface bases at nominally equal settings disrupted the original field '
           'regression. The Windows failure is retained in the [trace](release_trace.jsonl) '
           'and the work log. The historical comparison is against the earlier Linux field '
           'archive. No timing was recorded on the failing Windows tests.','',
           '| Medium | Through | Worst dB | Weak >3 | Weak worst dB | ΔF / peak |',
           '|:---|---:|---:|---:|---:|---:|']
    for row in lines:
        if row.get('historical'):
            d = row['historical']
            out.append(f"| {row['medium']} | {d['above_floor']} | {d['worst_dB']:.5f} | "
                       f"{d['weak_over_3dB']} | {d['weak_worst_dB']:.5f} | {d['relative_complex_peak']:.4g} |")
    out += ['','Recheck ordering on the same Linux hardware using a changed NumPy instruction '
            'dispatch and the newer wheels from the Windows run. AVX2 here means disabling '
            'NumPy’s AVX-512 targets. This does not change the Zig library. See the separate '
            '[non-AVX2 emulation checks](PORTABLE.md). Stable uses the sorted edge or vertex ID '
            'to break priority ties. Signatures show eight leading hexadecimal characters of '
            'SHA-256 over ordered little-endian int64 triangle indices and over coordinates '
            'rounded to multiples of 10⁻¹⁰ m. The raw trace keeps sixteen. These samples test '
            'two inputs and do not establish bitwise reproducibility for arbitrary geometries.','',
            '| Host | NumPy | SciPy | Law | Stable | Currents | First collapse | Final faces | Final points |',
            '|:---|:---|:---|:---|:---|---:|:---|:---|:---|']
    for r in lines:
        start,split,first,last = r['sequence']
        host = r['system']+' '+r['dispatch']
        assert first[0]=='collapse' and last[0]=='fit_surface'
        if r['stable']:
            assert r['dof']==direct[r['medium']]['dof']
        out.append(f"| {host} | {r['numpy']} | {r['scipy']} | {r['medium']} | "
                   f"{r['stable']} | {r['dof']:,} | {first[2][:8]} | {last[2][:8]} | {last[3][:8]} |")
    for medium in direct:
        trace = [r for r in lines if r['medium']==medium]
        assert len({str(r['sequence'][:2]) for r in trace})==1
        assert len({str(r['sequence']) for r in trace if r['stable']})==1
        assert len({str(r['sequence']) for r in trace if not r['stable']})>1
    out += ['','## Same-mesh solver regression','',
            f"Linux x64 on {old[0]['cpu']}, four-core quota. Hosted x64 Windows Server 2022 "
            f"runners include {machines}. Request four BLAS and native workers "
            'except for the Linux direct controls. These used one worker and shared '
            'the host with the refined Austin plate solve. '
            'All use a fresh process per run. Time covers mesh reading through the solve. '
            'Peak MiB is process high water through checking the file. Linux uses RSS and Windows '
            'uses peak working set. Cross-machine times include different hosts and wheels.','',
            'PEC uses standard settings. Loaded uses a 100 + 15j Ω opaque impedance and survey '
            'sizing. The current production test uses automatic PEC and the symmetric impedance '
            'method with packed scratch. Check both against new [double-precision Linux fields]'
            '(release_controls.csv) obtained with direct angles and direct right-hand sides on '
            'the identical stable meshes. Keep the prior release thresholds of 5 × 10⁻⁵ on ΔF '
            'divided by the reference peak, 0.04 dB through the floor, 0.2 dB below it and '
            '5 × 10⁻⁵ on the relative residual.','',
            '| Run | Law | Currents | Method | s | MiB | Residual | ΔF / peak | Worst dB | Weak dB | Cross m |',
            '|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|']
    def write_row(name,r,d):
        out.append(f"| {name} | {r['medium']} | {r['dof']:,} | {r['method']} | {r['solve_s']:.2f} | "
                   f"{r['peak_MiB']:.1f} | {r['residual']:.4g} | {d['relative_complex_peak']:.5g} | "
                   f"{d['worst_dB']:.5g} | {d['weak_worst_dB']:.5g} | {r['cross_m']:.4g} |")
    for r in [*direct.values(),*linux,*windows]:
        if r['legacy']:
            continue
        key = r['medium']
        if r['system']=='win32':
            d = r
            label = f"Windows {r['run']}"
        else:
            label = 'Direct' if r['control'] else Path(r['save']).stem
            y = load(key,CONTROL)
            x = y if r['control'] else load(label,PLATFORMS)
            d = detail(x,y)
            if not r['control']:
                for k in ['worst_dB','weak_worst_dB','relative_complex_peak']:
                    np.testing.assert_allclose(d[k],r[k],atol=1.e-10)
        assert r['dof']==direct[key]['dof']
        assert d['relative_complex_peak']<=5.e-5 and d['worst_dB']<=.04 and d['weak_worst_dB']<=.2
        assert r['residual']<=5.e-5 and r['cross_m']<1.e-10
        write_row(label,r,d)
    out += ['','## Changes from the historical Linux meshes','',
            'For this table only, compare with the original Linux [PEC](MATCHED.md) and '
            '[impedance](CUTS.md) grids. Different edge orders can produce large changes '
            'below the floor without a loss of algebraic accuracy. Linux platform fields '
            'are archived [here](release_platforms.csv). Windows supplies scores in the job log.','',
            '| Run | Law | Currents | Method | s | MiB | Residual | ΔF / peak | Worst dB | Weak dB | Cross m |',
            '|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in [*old,*direct.values(),*linux,*windows]:
        name = Path(r['save']).stem if r.get('save') else (f"Windows {r['run']}" if r['system']=='win32' else 'Prior Linux')
        write_row(name,r,r.get('historical',r))
    out += ['','## Sensitivity to finer grids','',
            'Compare all Linux field sets with the 1.5 GHz controls from [MATCHED](MATCHED.md) for '
            'PEC and highRim from [LOADED](LOADED.md) for impedance. These controls also have '
            'discretization error. Differences here do not measure physical truth.','',
            '| Grid | Law | Through | Within 1 dB | >3 | Worst dB | Weak >3 | Weak worst dB | ΔF / peak |',
            '|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    def sensitivity(name,key,x):
        d = detail(x,fine[key])
        out.append(f"| {name} | {key} | {d['above_floor']} | {d['pct_1dB']:.3f}% | {d['over_3dB']} | "
                   f"{d['worst_dB']:.4f} | {d['weak_over_3dB']} | {d['weak_worst_dB']:.4f} | "
                   f"{d['relative_complex_peak']:.4g} |")
    for k,x in legacy.items():
        sensitivity('Historical',k,x)
        sensitivity('Stable direct',k,load(k,CONTROL))
    for r in linux:
        label = Path(r['save']).stem
        x = load(label,PLATFORMS)
        k = r['medium']
        sensitivity(label,k,x)
        d = detail(x,legacy[k])
        np.testing.assert_allclose(d['relative_complex_peak'],r['historical']['relative_complex_peak'],atol=1.e-12)
    out += ['','## Reproduce in tools/FULL_WAVE','',
            'Use the full GRIM checkout. The distributed library needs no compiler. '
            'The second trace line uses NumPy’s CPU feature override on Linux. For the '
            'wheel control repeat the first command under the NumPy and SciPy versions '
            'in the table. Capture the two lines starting with `FULL_WAVE grid` from '
            '`python -m unittest checks.long.Long.test_release_grids -v` on Windows. '
            'Pass the plain text logs in order to `--windows-log`. A single log works too. '
            'To regenerate the report and '
            'rescore committed fields run only the last command without `--collect`.','',
            '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
            'export LIMIT=AVX512F,AVX512_SKX,AVX512_CNL,AVX512_CLX,AVX512_ICL',
            'python -m checks.mesh_trace','NPY_DISABLE_CPU_FEATURES=$LIMIT python -m checks.mesh_trace',
            'python -m checks.mesh_trace --stable',
            'NPY_DISABLE_CPU_FEATURES=$LIMIT python -m checks.mesh_trace --stable',
            'mkdir -p scratch','(','  export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    for d in direct.values():
        out.append(f"  nice -n 15 python -m checks.release {d['medium']} --control --save {d['save']} || exit")
    out += [') >results/release_direct.jsonl','python -m checks.release_report --controls']
    for file in files:
        out.append('(')
        for r in read(file):
            prefix = 'NPY_DISABLE_CPU_FEATURES=$LIMIT ' if 'avx2' in r['save'] else ''
            flag = ' --legacy' if r['legacy'] else ''
            out.append(f"  {prefix}python -m checks.release {r['medium']}{flag} --save {r['save']} || exit")
        out.append(') >'+file)
    out += ['python -m checks.release_report --windows-log '+' '.join(f"scratch/windows{i}.txt" for i in hosts),
            'python -m checks.release_report --collect '+' '.join(files),'~~~','']
    (ROOT/'RELEASE.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/platform_linux.jsonl'])
    g = p.add_mutually_exclusive_group()
    g.add_argument('--controls',action='store_true')
    g.add_argument('--windows-log',nargs='+')
    g.add_argument('--collect',action='store_true')
    a = p.parse_args()
    if a.controls:
        collect(control_values(),CONTROL)
    elif a.windows_log:
        read_grid(a.windows_log)
    else:
        checks(a.files,a.collect)
