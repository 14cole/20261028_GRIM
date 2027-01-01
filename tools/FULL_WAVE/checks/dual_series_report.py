"""Rescore both public-solver builds against the high-precision sphere references."""
import csv

import numpy as np

from .dual_series import CASES, compare
from .krylov_report import ROOT, read, field
from .radial_report import references
from .tensor_cases import CHANNELS, directions


EXTRA = [('solid',.2,180),('solid',2.e-10,180),('weak',.02,180),
         ('matched',.02,180),('shell',.2,500),('shell',2.e-10,500),
         ('double',2.e-8,650),('solid',2.e-8,0),('strong',2.e-8,0),('double',2.e-8,0)]
EXPECTED = [(name,2.e-8,180) for name in CASES]+EXTRA


def load(name):
    rows = read(ROOT/(name+'.jsonl'))
    assert [(r['kind'],r['ka'],r['minimum']) for r in rows]==EXPECTED
    for r in rows:
        assert r['system']=='linux' and r['cpu']==rows[0]['cpu'] and r['threads']==1
        assert r['case']=='dual_series',r.get('reason')
        d = r['detail']
        assert d['algorithm']=='loop_tree' and d['relative_residual']<1.e-8
        v = d['loop_tree']
        assert d['dof']==sum(v[b][part] for b in ('electric','magnetic') for part in ('loops','tree'))
        assert v['regional_skins']==dict(shell=3,double=5).get(r['kind'],2)
        x,y = field(r),field(r,'truth')
        assert x.shape==y.shape==(168,4) and np.all(np.isfinite(x))
        old = compare(x,y,False)
        for k,value in r['score'].items():
            np.testing.assert_allclose(old[k],value,atol=2.e-9,rtol=2.e-9)
    return rows


def label(r):
    return f"{r['kind']} / {r['ka']:g} / {r['minimum'] or 'default'}"


def verify(r,y,writer):
    """Keep every changed null and every error over a dB, including weak samples."""
    x,old = field(r),field(r,'truth')
    v = compare(x,y,False)
    peak = v['peak_m']
    assert abs(y-old).max()/peak<2.e-10
    az,el,_ = directions(False)
    mask = abs(y)>1.e-12*peak
    former = abs(old)>1.e-12*abs(old).max()
    db = 20*np.log10(np.maximum(abs(x),peak*1.e-15)/np.maximum(abs(y),peak*1.e-15))
    for i,j in np.argwhere((mask & (abs(db)>1.)) | (mask!=former)):
        a,e = az[i//len(el)],el[i%len(el)]
        band = 'null' if not mask[i,j] else 'weak' if abs(y[i,j])<.01*peak else 'main'
        writer.writerow([r['kind'],r['ka'],r['minimum'] or 'default',a,e,CHANNELS[j],band,
                         db[i,j] if mask[i,j] else '',abs(x[i,j]),abs(y[i,j]),abs(old[i,j]),
                         abs(x[i,j]-y[i,j]),peak])
    assert len(v['misses'])==int((mask & (abs(db)>1.)).sum())
    return v


def stats(r,v):
    d = r['detail']
    weak = v['looks']-v['above_floor']
    delta = f"{v['weak_worst_dB']:.5g}" if weak else '–'
    return (f"| {label(r)} | {d['dof']:,} | {v['above_floor']}/{weak} | {v['pct_1dB']:.2f} | "
            f"{v['worst_dB']:.5g}/{delta} | {v['over_3dB']}/{v['weak_over_3dB']} | "
            f"{v['all_complex_peak']:.4g} | {v['zeros']} | {v['max_leakage_m']/v['peak_m']:.4g} | "
            f"{d['relative_residual']:.4g} | {d['dipole_check']['relative_change']:.4g} | "
            f"{len(d['alerts'])} |")


def times(r,other):
    d = r['detail']
    a,b = field(r),field(other)
    s = abs(a-b).max()/abs(a).max()
    assert d['dof']==other['detail']['dof'] and s<1.e-7
    return (f"| {label(r)} | {d['estimated_seconds']:.1f} | {d['estimated_bytes']/2**20:.1f} | "
            f"{r['wall']:.2f} | {r['cpu_s']:.2f} | {r['peak_MiB']:.1f} | "
            f"{other['wall']:.2f} | {other['cpu_s']:.2f} | {other['peak_MiB']:.1f} | "
            f"{s:.4g} |")


def repeat():
    runs = ['all 2e-8 180']+[f'{name} {x:g} {minimum}' for name,x,minimum in EXTRA]
    loop = 'for c in '+' '.join('"'+s+'"' for s in runs)+'; do'
    return [
        '', '## Repeat from the tool directory', '',
        'Use the [stored coefficients](RADIAL_PRECISION.md) or regenerate them first. '
        'For the previous design use the scratch build of the combined kernel from '
        '`checks.remainder_build` with Zig 0.13.0. Use `3b26c84` for the solver and '
        'field generator to recover this rotational treatment.','',
        '```bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'python -m checks.remainder_build --combined',
        'mkdir -p scratch/dual_control',
        'git archive 3b26c84 -- fullwave | tar -xf - -C scratch/dual_control',
        'export PYTHONPATH="$PWD/scratch/dual_control:$PWD"',
        'pilot=\'import sys,runpy,fullwave.native as n; n.__file__="scratch/remainder/native.py"; sys.argv=sys.argv[1:]; runpy.run_module(sys.argv[0],run_name="__main__",alter_sys=True)\'',
        loop,
        '  nice -n 19 python -P -c "$pilot" checks.dual_series $c || exit',
        'done >results/dual_series.jsonl',
        loop,
        '  nice -n 19 python -P -m checks.dual_series $c || exit',
        'done >results/dual_delivery.jsonl',
        '```', '',
        'From the report revision run `python -m checks.dual_series_report`.','']


def main():
    series = load('dual_series')
    rows = load('dual_delivery')
    host = rows[0]
    assert host['cpu']==series[0]['cpu']
    ref = references()
    text = [
        '# Transmission through electrically small regions', '',
        'These kernel comparisons use the surface solver at `3b26c84`. '
        'For the later treatment of exact input rotations see '
        '[the public repeat](DUAL_ORBITS.md#public-solver-check).','',
        'Compare the [balanced surface equations](../METHOD.md#low-frequency-transmission) '
        'to [spherical expansions](RADIAL_PRECISION.md). The expansion gives the '
        'reference for the continuous sphere. Start from a translated icosphere '
        'with three subdivisions. Use the public mesher for each problem. For '
        'the shell cases give only the metal core and specify layer thicknesses. '
        'Use the automatic algorithm below k₀D = 0.001 and request `loop_tree` '
        'explicitly at larger sizes. Use transparent subtraction on the weak '
        'case. The run label gives material, k₀a and the user-specified mesh '
        'minimum or default. Each material profile is in the reference table.','',
        'For a transmitter at 23° azimuth and 17° elevation compare all four '
        'channels at 168 receive directions. Separate main and weak returns at '
        '40 dB below the global reference peak. Give the main count first and '
        'the weak count second. Use a dash for empty groups. Count values at or '
        'below 1e−12 of peak separately and give maximum computed leakage there. '
        'Normalize leakage and maximum complex difference by peak. Dipole is '
        'the relative power difference from the leading radiation moments. '
        'Alerts are counted per run. They need not identify the affected channel.','',
        '| material / size / minimum | currents | samples | main % in 1 dB | worst dB | over 3 dB | field error | nulls | leakage | residual | dipole | alerts |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'transmission_misses.csv').open('w',newline='',encoding='utf-8') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(('material','ka','minimum','az_deg','el_deg','channel','band',
                         'signed_dB','magnitude_m','reference_m','double_reference_m','error_m','peak_m'))
        scores = [verify(r,ref[r['kind'],r['ka']],writer) for r in rows]
    text += [stats(r,v) for r,v in zip(rows,scores)]
    text += [
        '', 'See [all misses over 1 dB and all reclassified zeros](transmission_misses.csv). '
        'The dipole power check and a small linear residual cannot bound an individual '
        'amplitude. At k₀a = 0.2 higher multipoles and phase across the body also '
        'affect the power check.','',
        '## What failed','']
    tiny = rows[2]
    most = max(scores[9]['misses'],key=lambda m:abs(m['dB']))
    text += [
        f"With the original double reference the weak material at k₀a = 2e−8 had "
        f"a worst weak difference of {tiny['score']['weak_worst_dB']:.4f} dB. "
        'The higher precision calculation puts those returns below the numerical '
        'threshold. The absolute leakage remains. In contrast the weak material '
        f"at k₀a = 0.02 has a {most['dB']:+.5g} dB discrepancy in {most['channel']} "
        f"at ({most['az']:g}°, {most['el']:g}°). The actual complex error is "
        f"{most['delta_m']:.6g} m. This sample stays above the numerical cutoff.",'',
        'Coarse shells also miss main returns. On the two-layer example the '
        f"maximum moves from {scores[6]['worst_dB']:.5g} to {scores[13]['worst_dB']:.5g} "
        f"and then {scores[-1]['worst_dB']:.5g} dB as resolution increases. "
        'Assess physical thickness, discretization and weak responses independently.','',
        '## Two native builds','',
        f"Linux x64, {host['cpu']}, four-core quota, one native and BLAS worker "
        f"(NumPy {host['numpy']}, SciPy {host['scipy']}). These low-priority runs "
        'shared the host. Forecast comes from the planner with the separate build. '
        'Wall and process CPU seconds cover the call to solve including '
        'power checks. RSS includes Python and the reference, and is cumulative '
        'over the first seven cases in each group. Each subsequent case starts '
        'in a fresh process. Separate compiles the static-free integrands in '
        'another source file. Branch puts them in the ordinary kernel. Both '
        'solve the same input. Give maximum field change relative to peak.','',
        '| material / size / minimum | plan s | plan MiB | separate s | CPU s | MiB | branch s | CPU s | MiB | change |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    text += [times(r,o) for r,o in zip(rows,series)]
    text += repeat()
    (ROOT/'DUAL_FIELDS.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    main()
