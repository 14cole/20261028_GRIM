"""Separate a fixed-connectivity fit from a new source tessellation on PRIME."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .austin import tables,compare
from .austin_download import REV
from .prime_audit_report import load
from .rocket_report import read


ROOT = Path('results')
RAW = ROOT/'air_geometry.jsonl'
SOLVES = ROOT/'air_source.jsonl'


def report(check=False):
    raw,runs = read(RAW),read(SOLVES)
    assert len(raw)==8 and len(runs)==12
    cpu, = {r['cpu'] for r in raw+runs}
    assert all(r['threads']==4 and r['system']=='linux' and r['revision']==REV for r in raw+runs)
    doc = ['# How much does the supplied aircraft shape matter?','',
        'Use additional tessellations from [UT Austin](PRIME.md) at the same revision and in the '
        'published orientation. [University license](../checks/AUSTIN_LICENSE.txt). '
        'This is a follow-up to the [aircraft warning audit](PRIME_AUDIT.md). '
        'No fitted material properties, angles or levels.','',
        '## Shape differences before remeshing','',
        'For each input and the finer CC surface, measure distances in both directions at '
        'every vertex, edge midpoint and triangle centroid. Pool these samples for the RMS '
        'and 99th percentile. The maximum is sampled, without a bound between points. '
        'No attempt is made to infer the original CAD curvature. IVA and IVB share the same shape. '
        f'Linux x64, {cpu}, four CPU workers. One process per row, peak RSS in MiB.','',
        '| Shape | Input | Faces | CC faces | RMS μm | p99 μm | Input to CC max μm | CC to input max μm | s | MiB |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in raw:
        d = r['distances']
        doc.append(f"| {r['name']} | {r['mesh']} | {r['faces']:,} | {r['control']:,} | "
                   f"{d['rms_m']*1.e6:.2f} | {d['p99_m']*1.e6:.2f} | "
                   f"{d['input_to_mesh']['max_m']*1.e6:.2f} | {d['mesh_to_input']['max_m']*1.e6:.2f} | "
                   f"{r['seconds']:.2f} | {r['peak_MiB']:.1f} |")
    doc += ['','## Holding the current space connectivity fixed','',
        'Start with the AA input and its standard solver mesh. In **refit** change only the '
        'destination of the final normal-offset fit to CC. Keep the triangle connectivity, '
        'hard movement caps, local sizes, seams, symmetry and projection count. The test '
        'checks the connectivity digest and the current count. Moving vertices also changes '
        'basis functions, areas and normals. A better average fit need not improve a local '
        'feature. In **CC** start from the finer source and run the full automatic mesher. '
        'Use direct looks throughout. Compare the AA rerun with the coarse grid from the '
        'two-grid audit. The other rows compare with the AA rerun on the same angles, all '
        'four complex channels, normalized by peak magnitude.','',
        '| Run | Source | Currents | Moved vertices | Max shift μm | RMS to CC μm | Max to CC μm | Max ΔF / peak |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|']
    fields = {}
    refused = []
    for r in runs:
        label = f"{r['name']}-{r['ghz']:g}"
        key = label,r['choice']
        if r['case']=='refused':
            refused.append(f"* {label} {r['choice']}. {r['reason']}")
            continue
        assert r['case']=='fields'
        a = np.array(r['fields'],float).view(complex)
        assert a.shape==(361,4) and np.isfinite(a).all()
        if check:
            ((g,(az,refs)),) = tables(r['name'],r['band']).items()
            assert g==r['ghz']
            for tag,x in refs.items():
                result = compare(a[:,:2],az,x)
                for col in ('pct_1dB','over_3dB','worst_dB','weak_worst_dB','weak_over_3dB'):
                    np.testing.assert_allclose(result[col],r['scores'][tag][col],atol=1.e-10)
        dof = r['details']['dof']
        f = r['fit']
        fields[key] = (a,dof,f)
        if r['choice']=='AA':
            _,base = load(f"{r['name']}-AA-{r['ghz']:g}")
        else:
            base,count,control = fields[label,'AA']
            if r['choice']=='refit':
                assert count==dof and f['connectivity']==control['connectivity']
                np.testing.assert_allclose(f['starting']['rms_m'],control['starting']['rms_m'])
        d = f['ending'] or f['starting']
        change = abs(a-base).max()/abs(base).max()
        doc.append(f"| {label} | {r['choice']} | {dof:,} | {f['moved']:,} | {1.e6*f['max_m']:.2f} | "
                   f"{1.e6*d['rms_m']:.2f} | {1.e6*d['max_m']:.2f} | {change:.4g} |")
    doc += ['']+refused+['## Magnitude versus the published calculation','',
        'VV and HH, each sampled at 361 azimuths. Set the floor 40 dB below the published peak. '
        'The timing includes reading and preparing both tessellations, fitting, '
        'surface distance checks and solving. No elapsed time in this experiment is a '
        'production timing. The [raw rows](air_source.jsonl) include all four complex '
        'fields and separate measurement scores. [Every error over 3 dB](air_exceptions.csv).','',
        '| Run | Source | s | MiB | Through | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 dB | Weak worst dB |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'air_exceptions.csv').open('w',encoding='ascii',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow(['name','GHz','source','az_deg','channel','signed_dB','weak'])
        for r in runs:
            label = f"{r['name']}-{r['ghz']:g}"
            if r['case']=='refused':
                doc.append(f"| {label} | {r['choice']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} "
                           '| refused | — | — | — | — | — | — |')
                continue
            v = r['scores']['ref']
            for item in v['over_3dB_samples']:
                w.writerow([r['name'],r['ghz'],r['choice'],*item])
            doc.append(f"| {label} | {r['choice']} | {r['elapsed']:.2f} | {r['peak_MiB']:.1f} | "
                       f"{v['above_floor']} | {v['pct_1dB']:.2f}% | {v['over_3dB']} | "
                       f"{v['worst_dB']:.4f} | {v['looks']-v['above_floor']} | {v['weak_over_3dB']} | "
                       f"{v['weak_worst_dB']:.4f} |")
    doc += ['','## Reproduce','',
        'Use the four-worker environment described in the README. The report also uses the '
        'archived AA fields. Use `--check` to rescore from the downloaded reference tables.','',
        '~~~bash','python -m checks.austin_download --aircraft','for name in IVA IVC; do',
        '  for mesh in AA AB BB BC; do python -m checks.airframe "$name" "$mesh" --geometry || exit; done',
        'done >results/air_geometry.jsonl','(']
    doc += [f"  python -m checks.airframe {r['name']} {r['choice']} --band {r['band']} || exit" for r in runs]
    doc += [') >results/air_source.jsonl','python -m checks.airframe_report --check','~~~','']
    (ROOT/'AIRFRAME.md').write_text('\n'.join(doc),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--check',action='store_true')
    report(**vars(p.parse_args()))
