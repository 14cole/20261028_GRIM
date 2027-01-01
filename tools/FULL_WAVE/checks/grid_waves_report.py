"""Rebuild independent references and audit both NPZ planning policies."""
from argparse import ArgumentParser
import csv

import numpy as np

from .electrical_cells import result
from .grid_waves import JOBS,truth
from .krylov_report import ROOT,read,field
from .tensor_cases import compare,directions,CHANNELS


def collect(full):
    plans = read(ROOT/'npz_plan.jsonl')
    rows = read(ROOT/'npz_first.jsonl')+read(ROOT/'npz_routed.jsonl')
    if full:
        rows += read(ROOT/'npz_fields.jsonl')
    order = [(name,policy) for name in JOBS for policy in ('header','auto')]
    assert [(r['name'],r['policy']) for r in plans]==order
    assert [(r['name'],r['policy']) for r in rows]==(order if full else order[:2])
    assert all(r['case']=='npz_plan' for r in plans)
    assert all(r['case']=='npz_waves' for r in rows)
    for r in rows+plans:
        assert r['threads']==1 and r['system']=='linux' and r['cpu']==rows[0]['cpu']
        assert r['ka']==JOBS[r['name']][0]
    return plans,rows


def validate(rows):
    refs = {name:truth(name) for name in dict.fromkeys(r['name'] for r in rows)}
    az,el,_ = directions(False)
    out = []
    for r in rows:
        x,y = field(r),refs[r['name']]
        assert x.shape==y.shape==(len(az)*len(el),len(CHANNELS))
        np.testing.assert_allclose(y,field(r,'truth'),rtol=1.e-11,atol=1.e-13)
        if 'fine' in r:
            s = result(x,y,field(r,'fine'),field(r,'coarse'))
        else:
            s = compare(x,y,False)
        for k in s:
            if k!='misses':
                np.testing.assert_allclose(s[k],r['score'][k],rtol=1.e-10,atol=1.e-10)
        out.extend(dict(name=r['name'],policy=r['policy'],**m) for m in s['misses'])
    with (ROOT/'grid_misses.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,list(out[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(out)


def report(full):
    plans,rows = collect(full)
    validate(rows)
    h,a = rows[:2]
    s,t = h['score'],a['score']
    lines = [
        '# Choosing an internal wavelength for a spatial material file','',
        'A uniform high-index dielectric supplied on a grid used to be',
        'sized using its magnetic constant alone. On the translated sphere',
        f'that left {s["over_3dB"]} samples over 3 dB, even with a final relative',
        f'residual of {h["detail"]["relative_residual"]:.3g}. The two-grid comparison',
        f'flagged {s["over_3dB"]-s["quiet"]} of those samples. Exact reduction',
        f'to the scalar boundary problem took the worst error from {s["worst_dB"]:.5g}',
        f'to {t["worst_dB"]:.5g} dB. See also the [constant tensor trial](HIGH_CONTRAST.md).','',
        'The header control skips file-based wavelength planning and reduction.',
        'Automatic sizing checks all supporting knots after memory admission.',
        'Only a fully covered, exactly uniform scalar law can be reduced here.',
        'The radial case stores both varying tensors. The warped case maps',
        'a uniform lossy virtual sphere to full tensors with off-diagonal',
        'entries. Graded uses a varying scalar permittivity. The comparison',
        'includes trilinear interpolation error relative to the continuous',
        'laws, triangulation and field discretization.','',
        '## Forecast before solving','',
        'The index column is the bound used for sizing, with an asterisk',
        'if any property is omitted. Sizes are cells along one axis of the',
        'cube, from first to last grid, or total surface currents. Bytes',
        'are the maximum planned over stages and time is the sum. These',
        'estimates can miss the iteration count or processor contention.','',
        '| case | policy | k₀a | index | size | planned s | planned MiB |',
        '|---|---|---:|---:|---|---:|---:|',
    ]
    for r in plans:
        q = r['plan']
        a0 = q[-1]
        if 'volume_resolution' in a0:
            v = a0['volume_resolution']
            assert bool(v['unresolved'])==(r['policy']=='header')
            index = f'{v["index"]:.4f}'+(' *' if v['unresolved'] else '')
            size = ' → '.join(str(b['shape'][0]) for b in q)
        else:
            assert r['policy']=='auto' and r['name']=='uniform'
            index,size = 'surface',str(a0['dof'])
        lines.append(f'| {r["name"]} | {r["policy"]} | {r["ka"]} | {index} | {size} | '
                     f'{sum(d["estimated_seconds"] for d in q):.2f} | '
                     f'{max(d["estimated_bytes"] for d in q)/2**20:.1f} |')
    az,el,tx = directions(False)
    lines.extend([
        '','## Measured fields','',
        f'Linux, {h["cpu"]}, one core, NumPy {h["numpy"]}, SciPy {h["scipy"]}.',
        'A separate job shared the host. Wall and CPU seconds cover the',
        'call to solve, including file reads. Peak RSS is process-wide.',
        f'Illumination at {tx} degrees, {len(az)} azimuths, {len(el)} elevations,',
        'both incident and receive polarizations. Use the peak magnitude of',
        'the independent sphere solution across all channels. Report samples',
        'within 40 dB of it first and weaker samples after the slash.',
        'Exclude exact nulls below 1e−12 of peak and report their largest',
        'leakage separately. Empty groups have a dash. A quiet miss is',
        'over 3 dB without a local change flag. A dash means no second grid.',
        'See [every signed miss over 1 dB](grid_misses.csv).','',
        '| case | policy | samples | % within 1 dB above floor | worst dB | over 3 dB | quiet misses | wall s | CPU s | peak MiB |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|',
    ])
    for r,plan in zip(rows,plans):
        d = r['detail']
        expected = plan['plan'][-1]
        assert (d.get('shape') or d['dof'])==(expected.get('shape') or expected['dof'])
        p = r['score']
        n,w = p['above_floor'],p['looks']-p['above_floor']
        quiet = f'{p["quiet"]}/{p["quiet_weak"]}' if 'quiet' in p else '–'
        weak = f'{p["weak_worst_dB"]:.5g}' if w else '–'
        lines.append(f'| {r["name"]} | {r["policy"]} | {n}/{w} | {p["pct_1dB"]:.2f} | '
                     f'{p["worst_dB"]:.5g}/{weak} | {p["over_3dB"]}/{p["weak_over_3dB"]} | {quiet} | '
                     f'{r["wall"]:.2f} | {r["cpu_s"]:.2f} | {r["peak_MiB"]:.1f} |')
    lines.extend([
        '','Power is the normalized worst violation for losslessness on the',
        'uniform case and passivity elsewhere. A small value cannot certify',
        'an individual channel. The field error is max |ΔF| / max |F|.','',
        '| case | policy | final unknowns | alerts | power | field error | nulls | leakage m |',
        '|---|---|---:|---:|---:|---:|---:|---:|',
    ])
    for r in rows:
        d,p = r['detail'],r['score']
        lines.append(f'| {r["name"]} | {r["policy"]} | {d["dof"]} | {len(d["alerts"])} | '
                     f'{d["power_check"]["relative_violation"]:.3g} | {p["all_complex_peak"]:.4g} | '
                     f'{p["zeros"]} | {p["max_leakage_m"]:.4g} |')
    lines += [
        '','## Repeat from the tool directory','',
        '```sh',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'nice -n 19 python -m checks.grid_waves uniform header >results/npz_first.jsonl',
        'nice -n 19 python -m checks.grid_waves uniform auto >results/npz_routed.jsonl',
        'for name in uniform radial warped graded; do',
        '  for p in header auto; do',
        '    nice -n 19 python -m checks.grid_waves "$name" "$p" --plan || exit',
        '  done',
        'done >results/npz_plan.jsonl',
    ]
    if full:
        lines += [
            'for name in radial warped graded; do',
            '  for p in header auto; do',
            '    nice -n 19 python -m checks.grid_waves "$name" "$p" || exit',
            '  done',
            'done >results/npz_fields.jsonl',
        ]
    lines += ['python -m checks.grid_waves_report'+(' --full' if full else ''),'```','']
    (ROOT/'GRID_WAVES.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--full',action='store_true')
    report(**vars(parser.parse_args()))
