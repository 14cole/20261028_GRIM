"""Recompute two-ball shape derivatives and every correction from complex data."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import csv
import json

import numpy as np

from .audit import require
from .repeated import package,field
from .volume_series_report import error


ROOT = Path('results')
ARCHIVE = ROOT/'radius_fields.npz'
NAMES = ('field','surface','smooth')
CHANNELS = ('VV','HH','VH','HV')


def rows(method):
    with (ROOT/f'radius_{method}.jsonl').open(encoding='utf8') as source:
        return [json.loads(s) for s in source]


def archive(controls,solves):
    saved = {}
    for group,stem in ((controls,'radius'),(solves,'motion')):
        for r in group:
            tag = r['label']
            with np.load(Path('scratch')/f'{stem}-{tag}.npz') as f:
                for k in f.files:
                    saved[tag+'_'+k] = f[k]
    package(ARCHIVE,saved)


def rel(x,y):
    require(x.shape==y.shape and np.isfinite(x).all() and np.isfinite(y).all(),'Malformed data')
    return float(abs(x-y).max()/abs(y).max())


def trial(row,data,original,counts,sink):
    key = row['label']
    label = key.rsplit('-',1)[0]
    s = field(data,key+'_scale')
    sx = field(data,label+'_scale')
    err = rel(s,sx)
    np.testing.assert_allclose(err,row['scale_error'],rtol=1.e-10)
    def old(suffix):
        return field(original,key+'_'+suffix)
    raw = field(data,key+'_field')
    np.testing.assert_array_equal(raw,old('field'))
    truth = old('reference')
    az,el = old('az').real,old('el').real
    require(raw.shape==s.shape==truth.shape==(len(az)*len(el),4),'Incorrect channels')
    d = row['details']
    ht = row['height_m']
    timing = (f"| {key} | {d['dof']:,} | {row['seconds']:.3f} | {row['cpu_s']:.3f} | "
              f"{row['peak_MiB']:.1f} | {row['extra_s']:.3f} | "
              f"{ht['surface']*1.e3:.5g} | {ht['smooth']*1.e3:.5g} | {err:.5g} |")
    measures,grid = [],[]
    values = [raw]+[raw+field(data,key+'_'+n) for n in NAMES[1:]]
    for name,x in zip(NAMES,values,strict=True):
        t = error(x[:,None,:],truth[:,None,:])
        db,main,weak = (t[k][:,0] for k in ('db','main','weak'))
        require(np.isfinite(db).all(),'Invalid dB error')
        grid.append(db)
        measures.append(f"| {key} | {name} | {int(main.sum())} | {t['pct']:.3f} | "
                        f"{t['off']} | {t['band']:.5g} | {int(weak.sum())} | "
                        f"{t['missed']} | {t['dark']:.5g} | {t['peak']:.5g} | {t['leak']:.4g} |")
        for area,mask in [('main',main),('weak',weak)]:
            q = counts[row['level'],area,name]
            miss = abs(db)>3.
            initial = abs(grid[0])>3.
            q['total'] += int(mask.sum())
            q['within'] += int((mask&(abs(db)<=1.)).sum())
            q['bad'] += int((mask&miss).sum())
            q['saved'] += int((mask&initial&~miss).sum())
            q['new'] += int((mask&~initial&miss).sum())
            q['worst'] = max(q['worst'],float(abs(db[mask]).max(initial=0.)))
            q['abs'] = max(q['abs'],t['peak'])
    for i,j in np.argwhere((main|weak)&(abs(np.stack(grid)).max(0)>1.)):
        sink.writerow([key,az[i//len(el)],el[i%len(el)],CHANNELS[j],int(weak[i,j]),
                       *[v[i,j] for v in grid],abs(truth[i,j]),*[abs(v[i,j]-truth[i,j]) for v in values]])
    return timing,measures


def run(collect):
    controls = rows('control')
    solves = rows('tiny')+rows('mid')
    targets = {f'{k}-{g:g}' for k in ('pec','mixed','bulk','opaque') for g in (12,2,.25)}
    require({r['label'] for r in controls}==targets and len(controls)==len(targets),'Missing derivative')
    require({r['label'] for r in solves}=={t+'-'+m for t in targets for m in ('tiny','mid')}
            and len(solves)==2*len(targets),'Missing solve')
    cpu, = {r['cpu'] for r in controls+solves}
    ghz, = {r['ghz'] for r in solves}
    require({r['threads'] for r in controls+solves}=={1},'Thread count changed')
    if collect:
        archive(controls,solves)
    estimates,table,runs,summary = [],[],[],[]
    counts = defaultdict(lambda:defaultdict(int))
    with (ROOT/'radius_misses.csv').open('w',encoding='ascii',newline='') as out,\
            np.load(ARCHIVE) as data,np.load(ROOT/'traction_pairs.npz') as original:
        sink = csv.writer(out,lineterminator='\n')
        sink.writerow(['case','azimuth_deg','elevation_deg','channel','weak',
                       *[n+'_dB' for n in NAMES],'truth_m',*[n+'_err_m' for n in NAMES]])
        for r in controls:
            tag = r['label']
            measured = rel(field(data,tag+'_coarse'),field(data,tag+'_scale'))
            np.testing.assert_allclose(measured,r['relative'],rtol=1.e-8,atol=1.e-14)
            estimates.append(f"| {tag} | {r['degree']} | {r['seconds']:.3f} | {r['cpu_s']:.3f} | "
                             f"{r['peak_MiB']:.1f} | {r['peak_m']:.5g} | {measured:.4g} |")
        for r in solves:
            t,p = trial(r,data,original,counts,sink)
            runs.append(t)
            table.extend(p)
    for (m,area,name),q in counts.items():
        summary.append(f"| {m} | {area} | {name} | {q['total']} | {100.*q['within']/q['total']:.4f} | "
                       f"{q['bad']} | {q['saved']} | {q['new']} | {q['worst']:.6g} | {q['abs']:.6g} |")
    print('\n'.join(summary))
    write(cpu,ghz,estimates,table,runs,summary)


def write(cpu,ghz,estimates,table,runs,summary):
    lines = [
        '# First variations for facing material spheres','',
        'Change the radii by the same fraction while holding both centers fixed.',
        'The gap changes too. Compare the reaction of each monostatic channel',
        'with a differentiated independent vector spherical wave solution.',
        'Also test two different proposals for correcting a faceted solve.',
        'These are experiments. The production solver leaves all fields unchanged.',
        '',
        '## Normal velocity','',
        'Take the air normal pointing out of the obstacle. For motion V along it,',
        'apply reciprocity with the receiver illumination to the first-order',
        'transmission data on the original interface. Integrating the two',
        'tangential gradients by parts gives the jump in the bilinear normal',
        'stress from [TRACTION](TRACTION.md). With J = n × h, M = −n × E,',
        'h = η₀ H and the free-space wavenumber k,',
        '',
        '~~~text',
        'N = μ Jₐ·Jᵦ − ε Mₐ·Mᵦ − div Jₐ div Jᵦ/(k² ε) + div Mₐ div Mᵦ/(k² μ)',
        "F′ᵦₐ = k² ∫ V [N_air − N_inside] dS / (4π).",
        '~~~','',
        'A perfect conductor contributes the exterior terms in J. For nonzero',
        'constant scalar impedance z = Z/η₀, let S be the surface gradient of n.',
        'The linearized boundary error of the fields at fixed coordinates is',
        '',
        '~~~text',
        'E′ₜ − z n × h′ = −∇ₛ(V Eₙ) + z n × ∇ₛ(V hₙ)',
        '               + z V (2S − tr(S) I) J + jk V (z² − 1) J.',
        '~~~','',
        'Contract with jk Jᵦ/(4π) and integrate by parts. The curvature term',
        'vanishes on a sphere. The remainder gives the exterior N including M.',
        'This simplification cannot be transferred to a general impedance shape.',
        'All products are unconjugated. Sample the normal velocity at twelve',
        'points per triangle. Hold the solved currents fixed when evaluating',
        'these moments. For the radius derivative take V = n·(x − center).',
        '',
        '## Independent test of the derivative','',
        f'{cpu}, Linux x64, one thread under competing load. All runs at {ghz:g} GHz.',
        'The first number in each tag is the initial gap in mm. See [the pair',
        'study](TRACTION.md) for the cuts. [Geometry and properties](../checks/gaps.py)',
        'are identical for the current and multipole calculations. The reference',
        'uses centered fractional differences of 2e−5 and 1e−5 with azimuthal',
        'orders 11 and 14. Δ is maximum change over all directions and channels',
        'divided by the peak of the latter. This tests step and bandwidth together.',
        'It does not bound radial truncation error.',
        '',
        '| Pair | Degree | Wall s | CPU s | Peak MiB | Peak derivative m | Δ |',
        '|---|---:|---:|---:|---:|---:|---:|',*estimates,'',
        'Solves include meshing, currents and motion integrals. Extra is elapsed',
        'time inside the derivative callback. The heights are peak absolute',
        'normal displacement to the nearest input triangle (surface) and to the',
        'smooth sphere along the radius (smooth). Derivative error is scaled by',
        'the reference derivative peak. These runs use purposely inexpensive grids.',
        '',
        '| Pair and mesh | Currents | Wall s | CPU s | Peak MiB | Extra s | Surface mm | Smooth mm | Derivative error |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|',*runs,'',
        '## Do first variations fix weak returns?','',
        'Field is unmodified. Surface and smooth each add one first variation to',
        'that field. Smooth uses knowledge unavailable from general CAD. The',
        'reference is always the smooth solution. Main covers returns through',
        '40 dB down from the reference peak over all channels for one geometry.',
        'Weak stops at 1e−12 of peak field. Below that report absolute leakage.',
        'Saved and new count crossings of 3 dB relative to the raw calculation.',
        'Complex is the worst absolute complex error divided by the reference',
        'peak over **all** channels, repeated in the two bands for comparison.',
        '',
        '| Grid | Band | Estimate | Samples | ≤1 dB % | >3 | Saved | New | Worst dB | Complex |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|',*summary,'',
        '## Individual controls','',
        '| Pair and mesh | Estimate | Main | ≤1 dB % | >3 | Worst dB | Weak | >3 | Worst weak dB | Complex | Leakage m |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*table,'',
        '## Reproduction','',
        '[Multipole runs](radius_control.jsonl), [tiny](radius_tiny.jsonl),',
        '[mid](radius_mid.jsonl), [all derivatives](radius_fields.npz),',
        '[original fields](traction_pairs.npz) and [every look above 1 dB in',
        'any test](radius_misses.csv). The report rechecks the derivative errors',
        'and exact agreement with the original fields. Run `python -m checks.radius_report`',
        'to read the stored grids. For fresh runs first prepare the reference',
        'and traction pairs as in [TRACTION](TRACTION.md), then run',
        '',
        '~~~bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'for level in control tiny mid; do',
        '  (',
        '    for mm in 12 2 .25; do',
        '      for kind in pec mixed bulk opaque; do',
        '        nice -n 19 python -m checks.radius_motion "$kind" "$mm" "$level" || exit',
        '      done',
        '    done',
        '  ) >"results/radius_${level}.jsonl" || exit',
        'done',
        'python -m checks.radius_report --collect',
        '~~~','',
    ]
    (ROOT/'RADIUS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    run(**vars(p.parse_args()))
