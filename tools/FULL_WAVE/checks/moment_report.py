"""Reproduce the comparison at full resolution, including coarser and finer samples."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .moment_cuts import CASES,TRIAL,ANGLE,C0,R
from .volume_series_report import ROOT,read,grids,error,CHANNELS
from .volume_cuts import Profile,PROFILES,pattern,coefficients,control


ARCHIVE = ROOT/'moments.npz'


def target(name):
    source,a,b,n,looks,nf = CASES[name]
    if source=='tilted':
        return control(source)
    profile = Profile((2.5-.1j,0.,0.),(1.,0.,0.)) if source=='sphere' else PROFILES['constant']
    az = np.arange(looks)*360./looks
    el = np.full(looks,ANGLE[source][1])
    def exact(x):
        c = coefficients(profile,x,degree=24,analytic=True)
        return pattern(c,x/R,az,el)
    return np.stack([exact(x) for x in np.linspace(a,b,nf)],axis=1)


def key(r,grid):
    return f"{r['name']}_{r['mode']}_{grid}"


def score(row,grid,x,y,z,sink):
    name = row['name']
    source,a,b,n,looks,nf = CASES[name]
    assert x.shape==y.shape==(looks,nf,4)
    assert np.isfinite(x).all()
    m = error(x,y)
    h = error(x,z)
    v = abs(h['db'])
    change = float(np.max(v[m['main']]))
    weak = float(v[m['weak']].max(initial=0.))
    az = np.arange(looks)*360./looks
    ghz = np.linspace(a,b,nf)*C0/(2*np.pi*R*1.e9)
    for i,j,l in np.argwhere(~m['zeros']&((abs(m['db'])>1.)|(v>.05))):
        sink.writerow([name,row['mode'],grid,ghz[j],az[i],ANGLE[source][1],CHANNELS[l],int(m['main'][i,j,l]),
                       abs(x[i,j,l]),abs(y[i,j,l]),abs(z[i,j,l]),m['db'][i,j,l],h['db'][i,j,l]])
    def pair(u,w):
        return f'{u:.5g}/'+(f'{w:.5g}' if m['weak'].any() else '–')
    return (f"| {name} | {row['mode']} | {grid} | {m['main'].sum():,} | {m['weak'].sum():,} | "
            f"{m['pct']:.3f} | {pair(m['band'],m['dark'])} | {m['off']}/{m['missed']} | "
            f"{m['leak']:.4g} | {m['peak']:.4g} | {pair(change,weak)} | {h['peak']:.4g} |")


def timing(row,plain):
    profile = row['profile']
    info = list(grids(row))
    batches = profile.get('batches',[])
    if row['mode']=='release':
        batches = [b for d in info for b in d.get('direction_basis',{}).get('batches',[])]
    ranks = ','.join(str(n) for n in sorted(set(b['rank'] for b in batches))) or '–'
    degree = ','.join(str(n) for n in sorted(set(b['degree'] for b in batches))) or '–'
    count = sum(b['installed'] for b in batches)
    solves = sum(b['solves'] for b in batches)
    peak = max(q['relative_residual'] for q in info)
    alerts = sum(bool(q['alerts']) for q in row['details'])
    skipped = profile.get('no_step',sum(s.get('prechecked',0) for s in info))
    calls = profile['product']['calls']
    ratio = calls/plain['profile']['product']['calls']
    steps = sum(d['independent_looks'] for d in info)
    sizes = '+'.join(str(s) for s in sorted(set(max(q['shape']) for q in info)))
    return (f"| {row['name']} | {row['mode']} | {sizes} | {steps:,} | {degree} | {ranks} | "
            f"{count:,}/{solves:,} | {skipped:,} | {calls:,} | {ratio:.3f} | {peak:.3g} | {alerts} | "
            f"{row['wall']:.3f} | {row['cpu_s']:.3f} | {row['peak_MiB']:.1f} |")


def collect(rows):
    saved = {}
    for r in rows:
        with np.load(Path('scratch')/r['file'],allow_pickle=False) as d:
            for g in d.files:
                saved[key(r,g)] = d[g]
    np.savez_compressed(ARCHIVE,**saved)


def run(store,core):
    modes = ('plain','seed','once') if core else TRIAL
    rows = [r for mode in modes for r in read(ROOT/f'moment_{mode}.jsonl')]
    if store:
        collect(rows)
    host = rows[0]
    records = {(r['name'],r['mode']):r for r in rows}
    assert len(records)==len(rows)==len(CASES)*len(modes)
    assert all(r['cpu']==host['cpu'] and r['threads']==1 and r['system']=='linux' for r in rows)
    lines = [
        '# Independent volume illuminations on an angular cut','',
        'The explicitly coarse tilted case in [the frequency tests](VOLUME_CUTS.md) '
        'missed the 3 dB target. Repeat with the ordinary automatic grids, '
        'retaining both direct fields before any extrapolation. Also test '
        'the two sphere materials over several ranges of electrical size. '
        'All azimuths span a full turn. Compare each output to the continuous '
        'series or static dipoles used in the frequency tests.','',
        '| test | material | k₀a start | end | frequencies | azimuths | elevation |',
        '|---|---|---:|---:|---:|---:|---:|']
    for name,(source,a,b,n,looks,nf) in CASES.items():
        lines.append(f'| {name} | {source} | {a:g} | {b:g} | {nf} | {looks:,} | {ANGLE[source][1]:g}° |')
    lines += [
        '','## Direction selection','',
        'The ordinary solver already predicts a current from earlier frequencies, '
        'uses eligible angular symmetry and checks the Fourier fit. Keep these '
        'for plain, seed and basis. For the latter two, form a small matrix '
        'whose columns represent the Taylor coefficients of the plane waves '
        'for the actual sampled directions, after symmetry. Include both '
        'polarizations and the magnetic field when required. At degree n '
        'use all symmetric tensor powers of the direction through n. Stop '
        'at the first degree for which B^(n+1)/(n+1)! is below 0.005 times '
        'the relative solver tolerance. B is the wavenumber times half the '
        'diagonal of the active point box. The remainder bound follows from '
        'the unit modulus of the exponential on a real phase interval.','',
        'Use pivoted QR to select whole pairs of sources, then restore the '
        'phase of the box center and the cell average of each source. Omit '
        'batches above degree 9, with less than a quarter savings in direction '
        'count, or with interpolation weight sum above 16. The pilot uses '
        'the same stopping rule on the actual operator for every reconstructed '
        'column. Seed solves pivots at ordinary tolerance. It gives the remaining '
        'columns to GMRES with the predicted initial iterate and retains the '
        'independent residual test.'+('' if core else ' Basis repeats this with '
        'the pivot tolerance divided by twice the maximum weight gain or two, '
        'whichever is larger.'),'',
        'Once repeats seed but saves the convolution of the initial guess '
        'for the residual check only if the iteration returned the same vector '
        'and applied the convolution exactly once. A change to any entry '
        'forces a fresh product. This also tests frequency predictions on the '
        'pivot directions. Count these saved products separately.','',
        '## Realized work','',
        f"Linux x64, {host['cpu']}, shared four-core quota, NumPy {host['numpy']}, "
        f"SciPy {host['scipy']}. One low-priority worker and single-threaded "
        'BLAS. Fresh process per row. Time the full solve including both '
        'grids when used. Peak process RSS in MiB. Directions count both '
        'grids and validation rays, before multiplying by two polarizations. '
        'Report degrees and ranks of accepted batches, proposed columns and '
        'how many of these took at least one further iteration. Product count '
        'includes residual checks. Ratio compares to plain. Report worst '
        'relative residual, and frequency count with alerts.','',
        '| test | method | grid | directions | degrees | ranks | proposals/further | '
        'saved | products | ratio | residual | alerts | wall s | CPU s | MiB |',
        '|---|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    scores = []
    with np.load(ARCHIVE,allow_pickle=False) as fields, \
            (ROOT/'moment_misses.csv').open('w',encoding='utf8',newline='') as out:
        sink = csv.writer(out,lineterminator='\n')
        sink.writerow(['test','mode','grid','GHz','azimuth','elevation','channel','main',
                       'field_m','truth_m','plain_m','signed_dB','change_dB'])
        for name in CASES:
            y = target(name)
            plain = records[name,'plain']
            for mode in modes:
                r = records[name,mode]
                lines.append(timing(r,plain))
                for g in (('base','fine','result') if name=='auto' else ('result',)):
                    scores.append(score(r,g,fields[key(r,g)],y,fields[key(plain,g)],sink))
    lines += [
        '','## Per-sample checks','',
        'For each frequency take one peak across VV, HH, VH and HV. Give '
        'absolute dB maxima through −40 dB and then on weaker finite samples. '
        'Treat control values below 1e−12 of peak as zeros and show the '
        'maximum field there in meters. ΔF measures complex error relative '
        'to peak across all samples. Compare each grid against its plain '
        'counterpart using the analytic masks. See the [stored fields](moments.npz) '
        'and [changes over 0.05 dB or errors over 1 dB](moment_misses.csv).','',
        '| test | method | grid | main | weak | main % in 1 dB | worst dB | >3 | '
        'leak m | ΔF | vs plain dB | ΔF vs plain |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*scores,
        '','## Repeat from the tool directory','','```bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mkdir -p scratch/moment_control',
        'git archive bbf9f6a -- fullwave | tar -xf - -C scratch/moment_control',
        'export PYTHONPATH="$PWD/scratch/moment_control:$PWD"']
    for mode in modes:
        lines += [f"for c in {' '.join(CASES)}; do",
                  f'  nice -n 19 python -P -m checks.moment_cuts "$c" {mode} || exit',
                  f'done >results/moment_{mode}.jsonl']
    lines += ['unset PYTHONPATH','python -m checks.moment_report --collect'+
              (' --core' if core else ''),'```','']
    (ROOT/'MOMENTS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--collect',action='store_true',dest='store')
    parser.add_argument('--core',action='store_true')
    run(**vars(parser.parse_args()))
