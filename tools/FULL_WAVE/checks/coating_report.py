"""Monostatic comparison of actual layers and loaded surfaces, kept separate."""
import argparse
import csv
from pathlib import Path

from .compact_report import collect
from .large_pec import collect as save_fields,load
from .rocket_suite import detail

ARCHIVE = 'coating.csv'


def runs():
    return {tag:collect(tag)[0] for tag in ('loaded_dense','loaded_symmetric','loaded_standard',
                                            'loaded_fine','layer_survey')}


def write(rows):
    reference = load('loaded_fine',ARCHIVE)
    base = rows['loaded_dense']
    text = ['# Loaded skin and explicit layer on the finned body','',
        f"Linux x64, {base['cpu']}, {base['threads']} threads, one fresh process per measurement. "
        "The 100 inch GRIM assembly rocket, 360 azimuths at zero elevation. Some timings "
        "overlap other experiments or short test runs. MiB is peak process RSS. Each solve "
        "includes mesh generation. The [raw fields](coating.csv) are in meters, with the "
        "phase of the mesh origin for positive time convention.",'',
        '## 100 + 15j ohm opaque impedance, 1.5 GHz','',
        'Compare both copolar fields with the finest impedance run. The two cross channels '
        'vanish in the symmetry plane. Exact fields are unknown. The reference uses spacing '
        '0.132 wavelength, grading 0.55, fine quadrature and compression tolerance 5e−6. '
        'The survey rows differ in factorization on the same mesh. The [miss list]'
        '(coating_misses.csv) includes every difference exceeding 3 dB on either side of '
        'the floor 40 dB below the joint reference peak.', '',
        '| Solve | Currents | s | MiB | Above floor | Within 1 dB | >3 dB | Worst dB | Weak >3 | Weak worst dB | Max ΔF / peak |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with Path('results/coating_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','GHz','az_deg','channel','test_minus_finer_dB','below_minus40'])
        for name,row in rows.items():
            assert row['ghz']==1.5 and row['cpu']==base['cpu'] and row['threads']==base['threads']
            if not name.startswith('loaded'):
                continue
            s = detail(load(name,ARCHIVE),reference)
            title = row['options']['quality']+' '+row['options']['algorithm']
            data = f"| {title} | {row['details']['dof']} | {row['seconds']:.2f} | {row['peak_MiB']:.1f} "
            if name=='loaded_fine':
                text.append(data+'| control | – | – | – | – | – | – |')
            else:
                text.append(data+f"| {s['above_floor']} | {s['pct_1dB']:.2f}% | {s['over_3dB']} "
                            f"| {s['worst_dB']:.4f} | {s['weak_over_3dB']} | {s['weak_worst_dB']:.4f} "
                            f"| {s['relative_complex_peak']:.4f} |")
            for i,pol,db,weak in s['misses']:
                w.writerow([name,row['ghz'],i,pol,db,int(weak)])
    r = rows['layer_survey']
    d = r['details']
    text.extend(['','## Physical 2 mm layer over metal','',
        'The layer has εr = 2.72 − 0.08j and μr = 1.15 − 0.02j. It is a different '
        'boundary value problem from the impedance example. The sharp miter at the fin '
        'needs an explicit limit of 12 layer depths. Inspect the fabricated shape before '
        'using this idealization. The default limit rejects this offset.','',
        f"The 1.5 GHz survey run used {d['dof']} currents and took {r['seconds']:.2f} s "
        f"with {r['peak_MiB']:.1f} MiB peak. Projected residual {d['relative_residual']:.4g}, "
        f"interior peak {d['interior']['max_field']:.4g}, reciprocity error "
        f"{d['reciprocity_relative_peak']:.4g} of peak and held angle error "
        f"{d['angular']['relative_peak']:.4g} of peak. These checks do not estimate the "
        "discretization or modeling error. The physical error is unknown.",'',
        next(x for x in d['notes'] if x.startswith('Paired coating'))+'.','',
        '### Initial large layer plans','',
        'The following rows only timed preflight. No field was requested. The forecast '
        'is the internal cost model, with decimal GB. No accuracy can be inferred.', '',
        '| GHz | Plan s | MiB | Currents | Forecast s | Working GB | Disk GB | Decision |',
        '|---:|---:|---:|---:|---:|---:|---:|:---|'])
    for r in collect('layer_large_plans'):
        assert r['cpu']==base['cpu'] and r['threads']==base['threads']
        start = f"| {r['ghz']:g} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} "
        if r['case']=='refused':
            text.append(start+f"| – | – | – | – | {r['reason']} |")
        else:
            p = r['plans'][0]
            text.append(start+f"| {p['dof']} | {p['estimated_seconds']:.0f} "
                        f"| {p['estimated_bytes']/1.e9:.2f} | {p['estimated_disk_bytes']/1.e9:.2f} | Planned |")
    text.extend(['','## Repeat','',
        'The dense and symmetric impedance controls were recorded at 5920606 and 4864bee, '
        'respectively. Use 6dd2787 for the production numerics of the other original rows. '
        'Run from tools/FULL_WAVE. On this checkout omit --collect to regenerate the '
        'report from the saved archive. Shell redirections below assume UTF-8.','',
        '```sh',
        '''python -m checks.coated_suite loaded dense --ghz 1.5 3 --options '{"algorithm":"dense"}' > results/loaded_dense.jsonl''',
        '''python -m checks.coated_suite loaded symmetric --ghz 1.5 3 --reference dense --options '{"scratch_dir":"scratch","cache_waves":true}' > results/loaded_symmetric.jsonl''',
        'python -m checks.coated_suite loaded fine --ghz 1.5 --reference dense > results/loaded_fine.jsonl',
        '''python -m checks.coated_suite loaded standard --ghz 1.5 --reference fine --options '{"quality":"standard"}' > results/loaded_standard.jsonl''',
        '''python -m checks.coated_suite layer survey --ghz 1.5 --options '{"miter_limit":12,"scratch_dir":"scratch","cache_waves":true}' > results/layer_survey.jsonl''',
        '''python -m checks.coated_suite layer large --ghz 3 4 10 --plan --options '{"miter_limit":12,"scratch_dir":"scratch","scratch_gb":29.3,"leaf_size":2048}' > results/layer_large_plans.jsonl''',
        'python -m checks.coating_report --collect','```',''])
    Path('results/COATING.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--collect',action='store_true')
    rows = runs()
    if p.parse_args().collect:
        save_fields(rows,ARCHIVE)
    write(rows)
