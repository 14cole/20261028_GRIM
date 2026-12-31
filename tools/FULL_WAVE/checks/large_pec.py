"""Keep large-run fields for independent reuse even without a large computer."""
import argparse
import csv
from pathlib import Path
import json

import numpy as np
from .rocket_suite import detail

ROOT = Path('results')


def collect(records,filename='large_pec.csv'):
    path = ROOT/filename
    fields = {key:np.load(row['save']) for key,row in records.items()}
    with path.open('w',newline='',encoding='ascii') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['run','az_deg']+[f'{p}_{q}_m' for p in ('VV','HH','VH','HV') for q in ('real','imag')])
        for label,data in fields.items():
            assert data.shape==(360,4)
            for i,row in enumerate(data):
                writer.writerow([label,i,*np.ascontiguousarray(row).view(float)])


def load(label,filename='large_pec.csv'):
    with (ROOT/filename).open(encoding='ascii') as f:
        data = np.array([r[1:] for r in csv.reader(f) if r[0]==label],float)
    np.testing.assert_array_equal(data[:,0],np.arange(360))
    return np.ascontiguousarray(data[:,1:]).view(complex)


def records():
    return {name:json.loads((ROOT/(filename+'.jsonl')).read_text()) for name,filename in
            [('direct','rocket_10_spill'),('axial','ax10')]}


def write(runs):
    first = runs['direct']
    check = load('direct')
    prefix = ('The 100 inch GRIM assembly rocket, monostatic, '+str(len(check))+
              ' azimuths on the zero elevation cut. Linux x64, '+first['cpu']+
              ', '+str(first['threads'])+' threads. The project shares this four-core host '
              'with short tests and build tasks during both sweeps. The second also overlapped '
              'one-thread numerical experiments. Times include meshing, diagnostics and the solve. '
              'MiB is process peak resident memory. GB is decimal. Block storage includes the '
              'assembled compressed matrix. Cache storage is additional temporary disk. '
              'The operating system can also use free RAM as a file cache.')
    rows = ['# 10 GHz PEC sweep','',prefix,'',
            '**The physical error is unknown.** There are no measured fields for this model. '
            'The comparison checks two algebraic treatments of the same combined-field '
            'discretization. Both report an interior field warning near the nose. '
            'The complex [field samples](large_pec.csv) have the mesh origin phase, '
            'exp(+jwt) and RCS = 4π|F|².','',
            '| Run | Unknowns | s | MiB | Blocks GB | Cache GB | Projected residual | Reciprocity / peak | Interior maximum | Interior RMS |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for title,r in runs.items():
        assert r['cpu']==first['cpu'] and r['threads']==first['threads'] and r['ghz']==10
        d = r['details']
        h = d['hierarchy']
        rows.append(f"| {title} | {d['dof']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} "
                    f"| {h['piece_bytes']/1.e9:.2f} | {h.get('wave_cache',{}).get('bytes',0)/1.e9:.2f} "
                    f"| {d['relative_residual']:.4g} | {d['reciprocity_relative_peak']:.4g} "
                    f"| {d['interior']['max_field']:.5f} | {d['interior']['rms_field']:.5f} |")
    rows.extend(['','## Detailed comparison','',
            'Direct integrates all orbit rows. Both runs compress and factor with the '
            'hierarchical method. Axial also uses validated interpolation and caches all '
            'source waves. Compare VV and HH separately per angle against direct. Split '
            'at 40 dB below the reference peak. The two cross channels vanish by symmetry. '
            'Report the larger absolute leakage in meters.','',
            '| Run | Samples through floor | Within 1 dB | Worst dB | Weak worst dB | Complex error / peak | Cross m |',
            '|:---|---:|---:|---:|---:|---:|---:|'])
    for title,r in runs.items():
        x = load(title)
        s = detail(x,check)
        if title!='direct':
            np.testing.assert_allclose(s['worst_dB'],r['worst_dB'],atol=1.e-11)
        rows.append(f"| {title} | {s['above_floor']} | {s['pct_1dB']:.2f}% | {s['worst_dB']:.5g} "
                    f"| {s['weak_worst_dB']:.5g} | {s['relative_complex_peak']:.5g} "
                    f"| {np.max(np.abs(x[:,2:])):.3g} |")
    rows.extend(['','## Selected profile totals in seconds','',
              '| Run | Mesh | Integrate | Interpolate | Reduce | Compress | Factor | Excite | Solve |',
              '|:---|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for title,r in runs.items():
        t = r['details']['times']
        keys = 'assembly interpolation reduction compression factor excitation solve'
        cells = [r['details']['mesh_seconds']]+[t.get(key,0.) for key in keys.split()]
        rows.append(f'| {title} | '+' | '.join(f'{v:.2f}' for v in cells)+' |')
    h = runs['axial']['details']['hierarchy']['axial']
    rows.extend(['',f"Axial accepted {h['accepted']} of {h['trials']} attempted interpolants. "
             f"Including validation and retries, the integrated entry count was "
             f"{100*h['integrated_entries']/h['full_entries']:.2f}% of the direct count. "
             "Assembly got faster. The larger intermediate factors and extra reduction work "
             "took back much of that saving. These measurements predate early merging "
             "and compression after sector projection.",'',
             '## Repeat','',
             'Use the solver at 49b7cd2 for the first timing and 6d6016d for the second. '
             'Run in tools/FULL_WAVE with scratch created, preserving the first field file '
             'for the second test. Set OPENBLAS_NUM_THREADS and OMP_NUM_THREADS to 4. '
             'With current code, storage, timing and roundoff can change.','',
             '    python -m checks.measure rocket 10 --options \'{"quality":"survey","algorithm":"hierarchical","scratch_dir":"scratch"}\' --save scratch/spill-rocket-10.npy > results/rocket_10_spill.jsonl',
             '    python -m checks.rocket_suite run ax10 --options \'{"quality":"survey","algorithm":"axial","scratch_dir":"scratch","cache_waves":true}\' --ghz 10 --reference spill > results/ax10.jsonl',
             '','Run the following with the current comparison script. Omit --collect '
             'to score the included fields without a simulation.','',
             '    python -m checks.large_pec --collect',''])
    (ROOT/'LARGE_PEC.md').write_text('\n'.join(rows),encoding='utf8')


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--collect',action='store_true')
    runs = records()
    if p.parse_args().collect:
        collect(runs)
    write(runs)
