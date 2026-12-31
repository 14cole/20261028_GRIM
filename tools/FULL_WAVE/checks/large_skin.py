"""Audit the largest two-current RCS cut and the measured time and space limits."""
from argparse import ArgumentParser
import json
from pathlib import Path
import numpy as np

from .large_pec import collect,load
from .rocket_report import read
from .rocket_suite import detail


ROOT = Path('results')
SAMPLES = 'large_skin.csv'


def record(stem):
    row, = read(ROOT/(stem+'.jsonl'))
    assert row['case'] in ('production','refused') and row['ghz']==10
    assert row['model']['blocks']['*']['impedance']==[100.,15.]
    return row


def make(runs,store):
    first = next(iter(runs.values()))
    complete = {tag:r for tag,r in runs.items() if r['case']=='production'}
    if complete and store:
        collect(complete,SAMPLES)
    out = ['# 10 GHz impedance sweep','',
           f"{first['system'].capitalize()} x64, {first['cpu']}, {first['threads']} threads on a four-core quota, "
           'one fresh process for the full 100 inch GRIM assembly rocket. Short experiments and '
           'lower-priority single-thread runs shared the CPU and file cache. The sweep covers 360 '
           'azimuths on the equatorial cut. The local boundary condition is 100 + 15j ohms, with '
           'separate electric and magnetic currents. No volumetric layer is represented here. '
           'For a resolved material layer see [the separate experiments](COATING.md).','',
           '**Absolute error is unknown.** This geometry has no external field control at 10 GHz. '
           'Check each diagnostic independently. An interior cancellation error is a fraction '
           'of the incident field. The projected residual checks directly integrated rows. '
           'Neither bounds the error in a weak RCS value.','',
           'Wall time includes meshing, all polarizations, the direct factors, field evaluation '
           'and diagnostics. Compare with one hour per frequency. Memory is peak process RSS. '
           'Scratch is high-water temporary disk, including any factor paging. Decimal GB. '
           'The operating system can use additional RAM as a file cache.','',
           '| Run | Currents | Wall s | Hours | MiB | Scratch GB | Residual | Reciprocity / peak | Interior max | Interior RMS |',
           '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for tag,r in runs.items():
        assert (r['system'],r['threads'],r['cpu'])==(first['system'],first['threads'],first['cpu'])
        if tag not in complete:
            out.append(f"| {tag} | refused | {r['seconds']:.2f} | {r['seconds']/3600:.3f} | "
                       f"{r['peak_MiB']:.1f} | – | – | – | – | – |")
            continue
        d = r['details']
        h = d['hierarchy']
        m = h['scratch_io']
        assert m['live_bytes']==0
        out.append(f"| {tag} | {d['dof']:,} | {r['seconds']:.2f} | {r['seconds']/3600:.3f} | "
                   f"{r['peak_MiB']:.1f} | {m['peak_bytes']/1.e9:.2f} | {d['relative_residual']:.4g} | "
                   f"{d['reciprocity_relative_peak']:.4g} | {d['interior']['max_field']:.5g} | "
                   f"{d['interior']['rms_field']:.5g} |")
    for tag,r in runs.items():
        out.extend(['','## '+tag,''])
        if tag not in complete:
            out.append(r['reason'])
            continue
        x = load(tag,SAMPLES)
        assert np.isfinite(x).all() and x.shape==(360,4)
        d = r['details']
        h = d['hierarchy']
        a = h['axial']
        m = h['scratch_io']
        out.extend([f"{d['rows']:,} physical test rows, {d['sectors']} symmetry operations, "
                    f"{d['independent_looks']} independent directions. The sector sizes "
                    f"are {', '.join(map(str,d['sizes']))}. The largest compressed rank was "
                    f"{h['max_rank']:,}. The assembled matrix used {h['piece_bytes']/1.e9:.3f} GB. "
                    f"Summing all factor sizes gives {h['factor_bytes']/1.e9:.3f} GB, including factors "
                    "released before building the next. Total temporary transfers were "
                    f"{m['written_bytes']/1.e9:.2f} GB written and {m['read_bytes']/1.e9:.2f} GB read. "
                    f"The planner predicted {d['estimated_seconds']:.2f} s and budgeted "
                    f"{d['estimated_bytes']/1.e9:.3f} GB for memory.",'',
                    f"The time exceeded one hour by {r['seconds']-3600:.2f} s. Factorization "
                    f"alone took {d['times']['factor']:.2f} s. The work file received "
                    f"{h['displaced_factors']['bytes']/1.e9:.2f} GB in completed factor arrays. "
                    f"Solving the independent directions in groups of at most {h['chunk']} "
                    "required repeated reads of those arrays.",'',
                    f"Accepted {a['accepted']} of {a['trials']} interpolation trials. Integrated "
                    f"{a['integrated_entries']:,} of {a['full_entries']:,} possible physical entries "
                    "before accounting for transpose symmetry in the denominator. "
                    f"The [field samples]({SAMPLES}) give VV, HH, VH and HV in meters, exp(+jwt), "
                    "phase at the mesh origin. RCS = 4π|F|². The cross channels vanish in this "
                    f"symmetry plane. Maximum observed leakage {np.max(abs(x[:,2:])):.5g} m.",'',
                    '### Warnings',''])
        out.extend('* '+s for s in d['alerts'] or ['No warnings recorded'])
        out.extend(['','### Selected timings','',
                    '| Stage | s |','|:---|---:|',f"| Mesh | {d['mesh_seconds']:.2f} |"])
        for key,value in d['times'].items():
            out.append(f"| {key.replace('_',' ')} | {value:.2f} |")
        if tag!=next(iter(complete)):
            ref = next(iter(complete))
            s = detail(x,load(ref,SAMPLES))
            out.extend(['',f"Against {ref}, both co-polar channels, {s['pct_1dB']:.2f}% of "
                        f"{s['above_floor']} samples through −40 dB were within 1 dB. "
                        f"The worst difference through that floor was {s['worst_dB']:.5g} dB, "
                        f"and below it {s['weak_worst_dB']:.5g} dB. The maximum complex change "
                        f"was {s['relative_complex_peak']:.5g} of peak."])
    out.extend(['','## Reproduce from tools/FULL_WAVE','',
                'The initial sweep used 6dd2787. Its implementation predates packed work files, '
                'the newer processor paths and recalibration of the time estimate. '
                'Restore that implementation for historical performance. Use the present '
                'comparison script. Omit `--collect` to use the archived samples.','',
                '```bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4'])
    for tag,r in runs.items():
        label = Path(r['save']).name.split('-')[1]
        options = json.dumps(r['options'],separators=(',',':'))
        out.append(f"python -m checks.coated_suite loaded {label} --ghz 10 --options '{options}' "
                   f">results/{tag}.jsonl")
    out.extend(['python -m checks.large_skin --collect '+' '.join(runs),'```',''])
    (ROOT/'LARGE_SKIN.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    p.add_argument('files',nargs='*',default=['loaded10'])
    args = p.parse_args()
    make({s:record(s) for s in args.files},args.collect)
