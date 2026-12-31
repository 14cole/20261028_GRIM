"""Re-evaluate the 1.5 GHz rocket on both common and finer mesh controls."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np
from .metrics import score
from .compact_report import collect
from .edge_trial import VARIANTS


def controls():
    original = next(r for r in collect('baseline') if r.get('name')=='rocket' and r['ghz']==1.5)
    basic = dict(original,save='scratch/base-rocket-1.5.npy',details=dict(dof=original['dof']))
    common = next(r for r in collect('rocket_reference') if r['ghz']==1.5)
    first = collect('edge_1')
    assert first[-1]['save'].startswith('scratch/edge-control-')
    later = collect('thin_trial')
    assert len(first)==9 and len(later)==6
    tests = [('Baseline',basic),('Common',common)]
    tests.extend((r['save'].split('-')[1],r) for r in first[:-1])
    tests.extend((r['tag'],r) for r in later)
    return tests,first[-1],common


def fields(row):
    return np.load(row['save'])[:,:2]


def score_files(tests,control,common):
    truth = fields(control)
    peak = abs(truth).max()
    lower = fields(common)
    path = Path('results/edge_error.jsonl')
    with path.open('w',encoding='utf8') as out,open('results/edge_misses.csv','w',newline='') as fp:
        writer = csv.writer(fp,lineterminator='\n')
        writer.writerow(['variant','az_deg','pol','control_dB_below_peak','test_minus_control_dB','abs_change_m'])
        for name,r in tests:
            x = fields(r)
            scores = score(x,truth)
            print(json.dumps(dict(variant=name,vs_common=score(x,lower),**scores),allow_nan=False),file=out)
            delta = 20*np.log10(abs(x/truth))
            for i,j in np.argwhere(abs(delta)>1.):
                writer.writerow([name,i,('VV','HH')[j],f'{-20*np.log10(abs(truth[i,j])/peak):.6f}',
                                 f'{delta[i,j]:.6f}',f'{abs(x[i,j]-truth[i,j]):.8g}'])


def settings(name,r):
    if name=='Baseline':
        return 'external','−','−','−'
    if name=='Common':
        return '.132','.55','3%','fine'
    if 'selection' in r:
        return f"{r['spacing']:g}",'.65','3%',f"{r['rule']} × {r['ratio']:g}"
    v = VARIANTS[name]
    return v.get('spacing',.175),v.get('grading',.65),f"{v.get('share',.03):.0%}",v.get('quality','standard')


def main():
    p = ArgumentParser()
    p.add_argument('--score',action='store_true')
    tests,ref,lower = controls()
    if p.parse_args().score:
        score_files(tests,ref,lower)
    scored = collect('edge_error')
    text = ['# Rechecking every look on a finer finned-body mesh','',
        f"Linux x64, {ref['cpu']}, four-core quota. One BLAS thread and one native worker for "
        "the new sweeps. These ran alongside the large impedance test and other work, so "
        "the wall times are not a speed comparison. The two older rows use four threads. "
        "MiB is peak RSS per process. The geometry is the 100 inch assembly rocket at "
        "1.5 GHz. Each of the 360 azimuths includes VV and HH at zero elevation. Use "
        "the joint reference peak to set the floor at −40 dB. The finer mesh is another "
        "numerical control and has its own error. This is a training geometry.", '',
        f"The common mesh in [ROCKET.md](ROCKET.md) used {lower['details']['dof']:,} currents. "
        f"The new control uses {ref['details']['dof']:,}, target spacing 0.103 wavelengths, "
        f"grading 0.48, fine integration and hierarchical tolerance 5e−6. It took "
        f"{ref['seconds']:.2f} s and {ref['peak_MiB']:.1f} MiB with projected residual "
        f"{ref['details']['relative_residual']:.3g}. The maximum change from the common "
        f"mesh was {max(ref['worst_dB'],ref['weak_worst_dB']):.3f} dB including weak points.", '',
        '## Effect of changing the reference','',
        'The column “Old worst” uses the common mesh through its own floor. Every other '
        'error column uses the new control. See [the full miss list](edge_misses.csv) for '
        'each sample with an absolute change over 1 dB, including the control level, '
        'signed difference and absolute complex error.','',
        '| Variant | Currents | Threads | Wall s | MiB | Old worst dB | Through floor | Within 1 dB | >3 dB | Worst dB | Weak >3 | Weak worst dB | Max ΔF / peak |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for (name,r),v in zip(tests,scored,strict=True):
        assert v['variant']==name and r['cpu']==ref['cpu']
        common = '−' if name=='Common' else f"{v['vs_common']['worst_dB']:.3f}"
        text.append(f"| {name} | {r['details']['dof']} | {r['threads']} | {r['seconds']:.2f} | "
                    f"{r['peak_MiB']:.1f} | {common} | {v['above_floor']} | {v['pct_1dB']:.2f}% | "
                    f"{v['over_3dB']} | {v['worst_dB']:.3f} | {v['weak_over_3dB']} | "
                    f"{v['weak_worst_dB']:.3f} | {v['relative_complex_peak']:.4g} |")
    text.extend(['','The earlier standard mesh (current) has two HH errors over 3 dB at '
        '246° and 294° that crossed into the scored band as the control changed. '
        'They had been in the weaker group. Simply tightening integration or increasing '
        'the density everywhere did not reliably resolve those returns. In this small '
        'trial rim42s gave the narrowest worst error among the variants that reached '
        '99% within 1 dB on the new control. Check this choice at other frequencies '
        'and shapes before trusting it. The independent full-system residual did not '
        'flag all of these discretization errors.', '',
        '## Trial definitions','',
        'Spacing is in air wavelengths and grading multiplies the target at feature lines. '
        'Use the standard integration rule unless marked fine. For the local trials look '
        'inward from each original panel centroid for opposed panels within 0.92 times '
        'the target. Require the outward normals to have dot product below −0.8. '
        'Use the indicated fraction of the bulk target on those faces or their crease '
        'edges. Let the local target grow by 0.45 times distance. Apply the smaller '
        'of this cap and the existing target. These trials retain the original symmetry, '
        'geometry fit, gap protection and current basis.', '',
        '| Variant | Spacing | Grading | Magnetic share | Integration or local refinement |',
        '|:---|---:|---:|---:|:---|'])
    for name,r in tests:
        a,b,c,d = settings(name,r)
        text.append(f'| {name} | {a} | {b} | {c} | {d} |')
    text.extend(['','## Reproduce from tools/FULL_WAVE','',
        'Use [the common comparison](ROCKET.md) to generate the baseline and common '
        'reference arrays. Run the new control before the local sizing trials.', '',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'nice -n 15 python -m checks.edge_trial current share graded size balanced finer quadrature tighter control >results/edge_1.jsonl',
        """for model in 'face72 faces .72' 'face55 faces .55' 'rim42 rims .42' 'rim52 rims .52' 'face72s faces .72 --spacing .16' 'rim42s rims .42 --spacing .16'; do""",
        '  nice -n 15 python -m checks.thin_trial $model || exit',
        'done >results/thin_trial.jsonl',
        'python -m checks.edge_report --score',
        '```',''])
    Path('results/EDGES.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
