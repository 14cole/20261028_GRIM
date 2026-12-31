"""Compare localized fin meshes to the strongest available control per frequency."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np
from .compact_report import collect
from .rocket_suite import detail


def rows():
    for g in (1.5,3.,4.):
        baseline = next(r for r in collect('baseline') if r.get('name')=='rocket' and r['ghz']==g)
        yield 'Baseline',dict(baseline,save=f'scratch/base-rocket-{g:g}.npy')
        standard = next(r for r in collect('standard_agreement') if r['ghz']==g)
        yield 'Standard',dict(standard,save=standard['fields'])
        if g==1.5:
            yield 'Fin option',collect('profile_1.5')[0]
        if g==3.:
            yield 'Global',collect('edge_3')[0]
            yield 'Faces',collect('thin_3')[0]
            yield 'Rims',collect('rim_3')[0]
        if g==4.:
            yield 'Global',collect('edge_4')[0]
            yield 'Fin option',collect('fins_4')[0]


def rescore():
    with open('results/fin_errors.jsonl','w') as log,open('results/fin_misses.csv','w',newline='') as file:
        w = csv.writer(file,lineterminator='\n')
        w.writerow(['GHz','method','az_deg','pol','control_dB_below_peak','test_minus_control_dB',
                    'weak','absolute_field_error_m'])
        for kind,r in rows():
            g = r['ghz']
            prefix = 'edge-control' if g==1.5 else 'ref'
            truth = np.load(f'scratch/{prefix}-rocket-{g:g}.npy')[:,:2]
            x = np.load(r['save'])[:,:2]
            assert truth.shape==x.shape==(360,2)
            data = detail(x,truth)
            peak = abs(truth).max()
            db = 20*np.log10(np.maximum(abs(x),1.e-100)/np.maximum(abs(truth),1.e-100))
            below = -20*np.log10(np.maximum(abs(truth)/peak,1.e-15))
            for i,j in np.argwhere(abs(db)>1.):
                w.writerow([g,kind,i,('VV','HH')[j],f'{below[i,j]:.6f}',f'{db[i,j]:.6f}',
                            int(below[i,j]>40.),f'{abs(x[i,j]-truth[i,j]):.8g}'])
            print(json.dumps(dict(kind=kind,ghz=g,**data),allow_nan=False),file=log)


def main():
    p = ArgumentParser()
    p.add_argument('--score',action='store_true')
    if p.parse_args().score:
        rescore()
    pairs = list(zip(rows(),collect('fin_errors'),strict=True))
    cpu = pairs[0][0][1]['cpu']
    text = [
        '# Local sizing on the assembly rocket','',
        f'Linux x64, {cpu}, four-core quota. The 100 inch body, one frequency at a '
        'time, 360 azimuths at zero elevation. Count the VV and HH samples separately. '
        'The floor is 40 dB below the larger co-polar peak. Use the finer control in '
        '[EDGES.md](EDGES.md) at 1.5 GHz, then the common controls in '
        '[ROCKET.md](ROCKET.md) at 3 and 4 GHz. The reference is numerical, with unknown '
        'absolute error. All these cases informed the choice of the fin option.','',
        'Baseline and Standard are the earlier four-thread runs from ROCKET.md. These '
        'use a different solver and a different mesh respectively. The other runs used '
        'one native worker and one BLAS thread at reduced priority, sharing the machine '
        'with the large impedance run. Compare their errors and memory. Wall time depends '
        'on the competing load. MiB is peak process RSS. The full '
        '[miss list](fin_misses.csv) includes every discrepancy greater than 1 dB, even '
        'below the floor. Column “Interior” gives the largest field at the held interior '
        'points relative to the incident field when recorded.','',
        '| GHz | Method | Threads | Currents | Wall s | MiB | Through floor | Within 1 dB | >3 | Worst dB | Weak >3 | Weak worst dB | Max ΔF / peak | Interior |',
        '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for (kind,r),s in pairs:
        assert r['cpu']==cpu and r['ghz']==s['ghz'] and s['kind']==kind
        d = r.get('details',r)
        interior = f"{d['interior']['max_field']:.4g}" if 'interior' in d else '—'
        text.append(f"| {s['ghz']:g} | {kind} | {r['threads']} | {d['dof']:,} | {r['seconds']:.2f} | "
                    f"{r['peak_MiB']:.1f} | {s['above_floor']} | {s['pct_1dB']:.2f}% | "
                    f"{s['over_3dB']} | {s['worst_dB']:.3f} | {s['weak_over_3dB']} | "
                    f"{s['weak_worst_dB']:.3f} | {s['relative_complex_peak']:.4g} | {interior} |")
    text += ['',
        'Global uses 0.16 wavelength spacing throughout. Faces starts at 0.175 and reduces '
        'that target by a factor of 0.55 on opposing faces of thin features. Rims starts at '
        '0.16 and uses 0.42 of the target at sharp creases of these features. Both trials '
        'search up to 0.92 target lengths into the metal. The public fin option uses the '
        'rim rule with a reach of 1.4 target lengths. The 1.5 GHz trial also specified '
        'smaller factor leaves.','',
        'At 4 GHz the global change raised an interior warning. The fin option passed '
        'that check but still missed four weak samples by more than 3 dB. '
        'Neither an interior test nor agreement on strong returns bounds a null. '
        'The control itself could be the cause of a discrepancy.','',
        '## Planning the opposite-face search','',
        'The search limit is measured in target lengths. Plans give the detected area '
        'fraction, resulting unknown count and predicted solve memory. They do not assemble '
        'or solve a matrix. The broader search keeps both fin faces in the 4 GHz selection.','',
        '| GHz | Spacing | Limit | Area | Currents | Estimated GB |',
        '|---:|---:|---:|---:|---:|---:|']
    for r in collect('thin_plans'):
        text.append(f"| {r['ghz']:g} | {r['spacing']} | {r['limit']} | "
                    f"{100*r['selection']['fraction']:.2f}% | {r['details']['dof']:,} | "
                    f"{r['details']['estimated_bytes']/1.e9:.2f} |")
    text += ['','## Reproduce in tools/FULL_WAVE','',
        'Fetch the comparison source as described in [METHOD.md](../METHOD.md). Generate the baseline, '
        'common and standard fields with the first four commands. The checked-in rows '
        'use historical implementations for timing. New runs use the current code.','',
        '```bash',
        'python -m checks.baseline_suite',
        'python -m checks.rocket_suite run ref >results/rocket_reference.jsonl',
        'python -m checks.rocket_suite run standard >results/rocket_standard.jsonl',
        'python -m checks.rocket_suite score results/rocket_standard.jsonl >results/standard_agreement.jsonl',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'nice -n 15 python -m checks.edge_trial control >scratch/control-1.5.log',
        """nice -n 15 python -m checks.measure rocket 1.5 --options '{"threads":1,"fin_refine":true,"algorithm":"axial","leaf_size":512}' --save scratch/profile-rocket-1.5.npy --compare scratch/edge-control-rocket-1.5.npy >results/profile_1.5.jsonl""",
        'nice -n 15 python -m checks.edge_trial size --ghz 3 --algorithm axial >results/edge_3.jsonl',
        'nice -n 15 python -m checks.thin_trial face55 faces .55 --ghz 3 --algorithm axial --control ref >results/thin_3.jsonl',
        'nice -n 15 python -m checks.thin_trial rim42s rims .42 --spacing .16 --ghz 3 --algorithm axial --control ref >results/rim_3.jsonl',
        'nice -n 15 python -m checks.edge_trial size --ghz 4 --algorithm axial >results/edge_4.jsonl',
        """nice -n 15 python -m checks.measure rocket 4 --options '{"threads":1,"fin_refine":true,"algorithm":"axial"}' --save scratch/fins-rocket-4.npy --compare scratch/ref-rocket-4.npy >results/fins_4.jsonl""",
        'for ghz in 3 4; do',
        '  python -m checks.thin_trial face55 faces .55 --ghz "$ghz" --plan',
        '  python -m checks.thin_trial face55x faces .55 --limit 1.4 --ghz "$ghz" --plan',
        '  python -m checks.thin_trial face55s faces .55 --spacing .16 --limit 1.4 --ghz "$ghz" --plan',
        'done >results/thin_plans.jsonl',
        'python -m checks.fin_report --score',
        '```','',
        'Use `python -m checks.fin_report` alone to rebuild the table from the archived scores.','']
    Path('results/FINS.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
