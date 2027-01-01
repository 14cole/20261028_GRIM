"""Separate motion of the mesh from errors on the fixed current basis."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np

from .shape_cases import key,CASES,SETTINGS
from .rocket_report import read
from .volume_series_report import error


ROOT = Path('results')
VALUES = ROOT/'normal_motion.npz'
MISSES = ROOT/'normal_motion_misses.csv'
MODES = ('base','sample','surface','plane','smooth')


def pack(rows):
    archive = {}
    for a in rows:
        if a['case']=='refused':
            continue
        name = a['label']
        with np.load(Path('scratch')/f'shape-{name}.npz') as raw:
            archive.update({name+'_'+k:raw[k] for k in raw.files})
    np.savez_compressed(VALUES,**archive)


def inspect(r,data,summary,writer):
    name = r['label']
    def v(kind):
        x = data[name+'_'+kind]
        assert np.isfinite(x).all()
        return x
    y = v('reference')
    az,el = v('azimuth'),v('elevation')
    assert y.shape==(len(az),2) and az.shape==el.shape
    x = v('base')
    peak = abs(y).max()
    moves = []
    errors = []
    lines = []
    for mode in MODES:
        z = x if mode=='base' else x+v(mode)
        m = error(z[:,None,:2],y[:,None,:])
        band,weak = m['main'][:,0],m['weak'][:,0]
        above = int(band.sum())
        pre = abs(m['db'][:,0])
        errors.append(m['db'][:,0])
        failed = pre>3.
        motion = abs(z-x)[:,:2]
        if mode=='base':
            before = failed
        new = failed&~before
        moves.append(motion)
        cross = abs(z[:,2:]).max()
        for group,b in [('all',band),('weak',weak)]:
            if not b.any():
                continue
            for solid in ('pooled',r['name']):
                d = summary[solid,mode,group]
                d['checked'] += int(b.sum())
                d['max'] = max(d['max'],float(pre[b].max()))
                d['good'] += int((pre[b]<=1).sum())
                d['off'] += int(failed[b].sum())
                d['saved'] += int((before&~failed)[b].sum())
                d['added'] += int(new[b].sum())
                flag = motion>(1.-10.**(-.05))*abs(x[:,:2])
                d['flags'] += int(flag[b].sum())
                d['missed'] += int((before&~flag)[b].sum())
        lines.append(f"| {name} | {mode} | {above} | {m['pct']:.3f} | {m['off']} | "
                     f"{m['band']:.5g} | {weak.sum()} | {m['missed']} | {m['dark']:.5g} | "
                     f"{cross:.4g} | {m['peak']:.4g} |")
    bad = np.max(abs(np.stack(errors)),axis=0)>1.
    for i,j in np.argwhere(bad&(band|weak)):
        writer.writerow([name,az[i],el[i],('VV','HH')[j],int(weak[i,j]),
                         20*np.log10(abs(y[i,j])/peak),*[e[i,j] for e in errors],
                         *[a[i,j] for a in moves[1:]]])
    return lines


def write(inputs,collect):
    rows = [r for path in inputs for r in read(path)]
    assert len({r['label'] for r in rows})==len(rows)
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' and r['threads']==1 for r in rows)
    if collect:
        pack(rows)
    summary = defaultdict(lambda:defaultdict(int))
    tests,works,refused,cmd = [],[],[],[]
    with np.load(VALUES) as fields,MISSES.open('w',encoding='ascii',newline='') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow(['name','azimuth','elevation','channel','weak','reference_dB_from_peak',
                    *[s+'_dB' for s in MODES],*[s+'_delta_m' for s in MODES[1:]]])
        for row in rows:
            name,g,size = (row[k] for k in ['name','ghz','size'])
            assert row['label']==key(name,g,size) and g in CASES[name]
            if row['case']=='refused':
                refused.append(f"* {row['label']} refused after {row['seconds']:.1f} s, "
                               f"{row['peak_MiB']:.1f} MiB. {row['reason']}")
                continue
            tests.extend(inspect(row,fields,summary,w))
            scale = f"{row['scale']:.4g}" if row['scale'] is not None else '–'
            works.append(f"| {row['label']} | {row['dof']:,} | {row['order']} | {row['directions']} | "
                         f"{row['height']['surface']*1000:.4g} | {row['shift']:.4g} | {scale} | "
                         f"{row['solve_s']:.2f} | {row['variation_s']:.2f} | {row['seconds']:.2f} | "
                         f"{row['cpu_s']:.2f} | {row['peak_MiB']:.1f} |")
    totals = []
    for group in ('all','weak'):
        for solid in ['pooled',*CASES]:
            for mode in MODES:
                r = summary[solid,mode,group]
                if not r['checked']:
                    continue
                band = 'main' if group=='all' else group
                totals.append(f"| {band} | {solid} | {mode} | {r['checked']:,} | {r['good']:,} | "
                              f"{r['off']} | {r['max']:.5g} | {r['saved']} | {r['added']} | "
                              f"{r['flags']} | {r['missed']} |")
    sizes = list(dict.fromkeys(row['size'] for row in rows))
    for path in inputs:
        cmd.append('(')
        for r in read(path):
            cmd.append(f"  nice -n 19 python -m checks.shape_cases {r['name']} {r['ghz']:g} {r['size']} || exit")
        cmd.append(') >'+path.as_posix())
    lines = [
        '# First variation of the field with a moving PEC boundary','',
        'A separate test from [enriching the currents at fixed geometry](ENRICHMENT.md). '
        'Use the 3-D mesh from the ordinary remesher with mirrors, double precision, '
        'standard quadrature, dense combined-field factors and direct angles. '
        'Turn off cyclic modes, interior diagnostics and incident compression. '
        'Recover complete currents from the symmetry solutions. Check that their '
        'plane-wave projections reproduce all four original fields before computing '
        'any shape correction.','',
        'Let h be the desired displacement along the exterior normal. For direction '
        'and polarization a let Jₐ = n × η₀Hₐ, and Eₙₐ = j div Jₐ / k. The '
        'PEC condition differentiated on a smooth surface gives the incremental '
        'tangential field −∇ₛ(h Eₙₐ) − jk h Jₐ. Test the enforcing electric '
        'source with the reciprocal receive current Jᵦ. Integrate the gradient by '
        'parts on the closed surface. Multiply by −jk/(4π) to radiate. The '
        'first-order change in meters is','',
        '~~~text','δFᵦₐ = ∫ h (k² Jᵦ·Jₐ − div Jᵦ div Jₐ) dS / (4π).','~~~','',
        'Both products are bilinear without conjugation. A sharp ridge invalidates '
        'the smoothness assumption. On a panel of area A substitute (x−pᵢ)/(2A) '
        'and 1/A for each unit-flux half and its divergence. Integrate a 3 by 3 '
        'local correction matrix. Apply it to the incident columns in groups. '
        'No second factorization. See [the implementation](../checks/shape_variation.py).','',
        '* Base uses the input field prediction on the solver mesh. '
        'Sample and surface measure h by projecting the vector from a solver '
        'quadrature point to the nearest input triangle onto the solver normal. '
        'Use three points for sample and twelve for surface.',
        '* Plane intersects the solver normal with the closest old plane if the '
        'normals are within 45 degrees. Else use the surface value.',
        '* Smooth uses extra information, the analytic ball or prescribed meridian. '
        'This is a control. A general CAD mesh has no such information.',
        '* All corrections are applied once as F + δF. Preserve the phase at the '
        'origin. None corrects errors in the currents on the fixed geometry.','',
        '## Translation and dilation','',
        'A translation by t has h = n·t and δF = 2jk (r·t) F. Use t = '
        '(0.36, −0.48, 0.8) in the folded incident frame. Shift gives maximum '
        'absolute discrepancy divided by 2k times the maximum base amplitude. '
        'Dilation uses h = n·x. For the ball compare the derivative against a '
        'centered difference of the exact series with radius factors 1 ± 1e−5. '
        'Scale gives maximum relative discrepancy on both co-polar channels.','',
        f'Linux x64, {cpu}. One low-priority CPU and BLAS worker per solve on '
        'a shared four-core quota. Fresh process per case. H is maximum sampled '
        'absolute normal displacement. Order counts geometric isometries. '
        'Directions count pairs of solved columns. Solve time includes computing '
        'currents. Variation time includes both quadratures, validation and array '
        'export. Wall and CPU seconds include meshing. Peak process RSS in MiB.','',
        '| setting | minimum currents | wavelength step | grade |','|---|---:|---:|---:|',
        *(f'| {s} | {SETTINGS[s][0]} | {SETTINGS[s][1]} | {SETTINGS[s][2]} |' for s in sizes),'',
        '| shape-GHz-size | currents | order | directions | H mm | shift | scale | solve s | variation s | wall s | CPU s | MiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*works,'',*refused,'',
        '## Gains, new misses and flags','',
        'Use the exact sphere or the independent GHOST data for VV and HH. '
        'Band begins 40 dB below the joint peak in each run. Count finite '
        'responses down to 1e−12 times peak. Saved and new count movements '
        'out of or into the set above 3 dB error. Flag the original look if '
        'the correction exceeds (1−10^(−1/20)) times its amplitude. Missed '
        'counts original errors above 3 dB with no such flag.','',
        '| group | body | correction | looks | ≤1 dB | >3 | max dB | saved | new | flags | missed |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|',*totals,'',
        '## All test cases','',
        'Cross gives maximum leakage in meters. ΔF gives maximum co-polar complex '
        'error over the reference peak. [Original fields and derivatives](normal_motion.npz) '
        'and [individual looks above 1 dB on any method](normal_motion_misses.csv).','',
        '| case | method | main | % ≤1 dB | >3 | max dB | weak | >3 | max weak dB | cross m | ΔF |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*tests,'',
        '## Repeat from tools/FULL_WAVE','',
        'Use the reference checkout and GHOST to generate the control fields.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'python orchestration/checks/full_wave/bodies.py ../.. scratch/fixtures',
        'for q in fin duct; do python -m checks.ghost_compare "$q" --prepare || exit; done',
        *cmd,'python -m checks.shape_report --collect '+' '.join(str(p) for p in inputs),'~~~','']
    (ROOT/'NORMAL_MOTION.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('inputs',nargs='+',type=Path)
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
