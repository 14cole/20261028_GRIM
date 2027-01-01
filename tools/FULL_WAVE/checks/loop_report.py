"""Recompute the small-argument errors of the ordinary and split systems."""
from argparse import ArgumentParser
import csv

import numpy as np

from .krylov_report import ROOT,field,read
from .long_wave import BODIES,truth,directions,compare,SCALES as INITIAL
from .loop_trial import METHODS,SCALES
from .tensor_cases import CHANNELS


def collect(r,writer):
    kind = r.get('kind','pec')
    title = r.get('method',kind)
    if r.get('loop_tree'):
        title = 'release'
    mono = r.get('mono',False)
    x = field(r)
    y = truth(kind,r['ka'],mono)
    np.testing.assert_allclose(field(r,'truth'),y,rtol=1.e-11,atol=abs(y).max()*1.e-14)
    score = compare(x,y,mono)
    for key in ('worst_dB','weak_worst_dB','max_leakage_m','all_complex_peak','pct_1dB',
                'over_3dB','weak_over_3dB'):
        np.testing.assert_allclose(r['score'][key],score[key],atol=1.e-10)
    az,el,_ = directions(mono)
    size = r.get('dof') or r['detail']['dof']
    for m in score['misses']:
        assert m['channel'] in CHANNELS and m['az'] in az and m['el'] in el
        writer.writerow([r['case'],title,r['ka'],size,m['az'],m['el'],m['channel'],
                         int(m['weak']),m['dB'],m['delta_m']])
    leak = score['max_leakage_m']/score['peak_m']
    details = f"{r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f}"
    errors = (f"{score['pct_1dB']:.3f} | {score['worst_dB']:.5g} | {score['weak_worst_dB']:.5g} | "
              f"{score['over_3dB']}/{score['weak_over_3dB']} | {score['all_complex_peak']:.4g} | {leak:.3g}")
    return f"| {r['ka']:g} | {title} | {size:,} | {details} | ",errors+' |'


def public(text,rows,w):
    text += ['','| k₀a | Model | Unknowns | Wall s | CPU s | MiB | Residual | Within 1 dB % | Worst dB | Weak dB | Over 3 dB | ΔF | Null |',
             '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        assert r['case']=='long_wave'
        first,last = collect(r,w)
        text.append(first+f"{r['detail']['relative_residual']:.3g} | "+last)


def checks(text,rows):
    assert [(r['ka'],r['minimum']) for r in rows]==[
        (x,300) for x in (.2,.03,.003,.00051,2.e-6,2.e-8,2.e-10)]+[(.003,0),(2.e-8,0)]
    text += ['','Each calculation also requests lossless power balance. '
             'Power is the relative violation of the optical theorem on '
             'the two incident polarizations. Dipoles measures the spectral '
             'norm difference between the integrated radiation matrix and the '
             'one reconstructed from current moments, relative to the larger '
             'norm. The moment calculation omits higher multipoles and '
             'retardation. It tests the radiation calculation only. It cannot '
             'certify extinction, correct induced currents or an individual look. '
             'Keep the original optical test visible even when cancellation '
             'destroys its precision. E is the maximum interior field divided '
             'by incident amplitude. Plan gives the time and memory forecast. '
             'The last two rows use automatic resolution.','',
             '| k₀a | k₀D | k₀h | Loops | Tree | Plan s | Plan MiB | E | Power | Dipoles | Alerts |',
             '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        d = r['detail']
        q = d['loop_tree']
        power = d['power_check']
        assert d['algorithm']=='loop_tree' and d['residual_type']=='scaled loop and tree'
        assert q['loops']+q['tree']==d['dof']
        assert (q['electrical_size']<1.e-3)==bool(power.get('extinction_uncertain'))
        assert bool(r['minimum'])==('minimum' in r['options'])
        text.append(f"| {r['ka']:g} | {q['electrical_size']:.4g} | {q['scale']:.4g} | "
                    f"{q['loops']:,} | {q['tree']:,} | {d['estimated_seconds']:.2f} | "
                    f"{d['estimated_bytes']/2**20:.1f} | {d['interior']['max_field']:.3g} | "
                    f"{power['relative_violation']:.4g} | {d['dipole_check']['relative_change']:.4g} | "
                    f"{len(d['alerts'])} |")


def write(release):
    baseline = read(ROOT/'long_wave.jsonl')
    fixed = read(ROOT/'loop_trial.jsonl')
    assert [(r['ka'],r['kind']) for r in baseline]==[(x,m) for x in INITIAL for m in BODIES]
    assert len(fixed)==2*len(SCALES)*len(METHODS)
    trials = {(r['sub'],r['ka'],r['method']):r for r in fixed}
    extra = read(ROOT/'loop_public.jsonl') if release else []
    meta = baseline[0]
    assert all(r['threads']==1 and r['cpu']==meta['cpu'] and r['system']=='linux' for r in baseline+fixed+extra)
    text = ['# Low-frequency surface currents','',
            'Use an off-center sphere of radius 0.1 m with incident azimuth 23° '
            'and elevation 17°. Compare four channels at 168 directions with '
            'independent spherical Bessel series truncated after order eight. '
            'The analytical shape is smooth. The solver mesh has flat facets. '
            'The dB target covers responses through −40 dB of the reference peak. '
            'Give the percentage within 1 dB, worst dB error in band and below '
            'and counts over 3 dB in each group. Treat values at most 10⁻¹² of '
            'peak as analytical nulls. Weak error is zero if there are no weaker '
            'finite samples. ΔF is the maximum absolute complex difference over '
            'the reference peak. Null is the largest leakage over that peak. '
            'See [every difference over 1 dB](loop_misses.csv), including failed '
            'numerical trials. The JSON lines contain all computed phasors.','',
            f"Linux x64, {meta['cpu']}, one thread for native operators and BLAS, "
            'low-priority jobs running with other tasks on a four-core quota. '
            'Report process CPU and wall seconds. Peak resident memory includes '
            'Python and the independent reference. The fixed-mesh process is reused '
            'for all methods and sizes at one subdivision. Its RSS is cumulative.','',
            '## Public solver near the original lower limit','',
            'One fresh process per calculation. Include mesh generation, a requested '
            'minimum of 300 and no angular interpolation or incident compression. '
            'PEC uses a 3% magnetic share. EFIE sets it to zero. Loaded uses '
            '100 + 15j Ω. The dielectric has εᵣ = 2.25 − 0.08j and μᵣ = 1.18 − 0.035j. '
            'The original electrical-size check stopped below k₀D = 0.001 for '
            'longest extent D.']
    with (ROOT/'loop_misses.csv').open('w',newline='',encoding='utf8') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['trial','method','ka','unknowns','az_deg','el_deg','channel','weak','signed_dB','absolute_m'])
        public(text,baseline,w)
        text += ['','## Fixed approximating polyhedra','',
                 'Take the same electric current fluxes in each method. Keep one '
                 'subdivision fixed for each table. The tests here deliberately '
                 'bypass the ordinary electrical-size and residual refusals. '
                 'The timing covers assembly, excitation, double precision LU '
                 'and radiation. It excludes preparation of the common mesh '
                 'and the separate LAPACK reciprocal condition estimate RCOND. '
                 'Residual is the largest Euclidean column error divided by '
                 'the corresponding right-hand side norm in the system solved.','',
                 '* EFIE assembles the ordinary electric equation. CFIE mixes in 3% magnetic testing.',
                 '* Project builds the original electric operator, then projects it into scaled loop and tree coordinates.',
                 '* Split assembles two balanced combinations using the same Helmholtz kernel. '
                 'Separate scalar and vector potentials before multiplying by the electrical '
                 'scales. Keep the charge contribution only on the tree block. '
                 'Both projected variants remove the constant plane-wave term analytically on loops.']
        for sub in [1,2]:
            text += ['',f'### Subdivision {sub}','',
                     '| k₀a | Method | Unknowns | Wall s | CPU s | MiB | RCOND | Residual | Within 1 dB % | Worst dB | Weak dB | Over 3 dB | ΔF | Null |',
                     '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
            for x in SCALES:
                for method in METHODS:
                    r = trials[sub,x,method]
                    first,last = collect(r,w)
                    text.append(first+f"{r['rcond']:.3g} | {r['residual']:.3g} | "+last)
        if release:
            text += ['','## Production loop and tree basis','',
                     'Same translated sphere as the first table with the stabilized '
                     'solver explicitly selected. The residual is in scaled coordinates.']
            public(text,extra,w)
            checks(text,extra)
    text += ['','## Reproduce from tools/FULL_WAVE','','~~~bash',
             'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             'for x in .3 .03 .003 .00051; do',
             '  for k in pec efie loaded dielectric; do',
             '    nice -n 19 python -m checks.long_wave "$k" "$x" 300 || exit',
             '  done','done >results/long_wave.jsonl',
             'for n in 1 2; do nice -n 19 python -m checks.loop_trial "$n" || exit; done >results/loop_trial.jsonl']
    if release:
        text += ['(',*[f"  nice -n 19 python -m checks.long_wave pec {r['ka']:g} {r['minimum']} --loop-tree --power || exit" for r in extra],
                 ') >results/loop_public.jsonl']
    text += ['python -m checks.loop_report'+(' --release' if release else ''),'~~~','']
    (ROOT/'LONG_WAVE.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--release',action='store_true')
    write(**vars(p.parse_args()))
