"""Compare duality of the four complex fields, then test against analytic and GHOST fields."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np

from .wall_duality import SPHERES,CYLINDERS,BOXES,MODES,exchange,inputs

ROOT = Path('results')
RAW = ROOT/'wall_exchange.npz'
TABLE = ROOT/'wall_exchange_misses.csv'


def key(r,role):
    return r['label']+'_'+role


def values(row):
    with np.load(Path('scratch')/('wall_'+row['label']+'.npz')) as a:
        return {key(row,role):a[role] for role in a.files}


def preflight(r):
    """Recover the grid target on the reactive control only."""
    from unittest.mock import patch
    from fullwave import solve,trace_law
    from .wall_duality import projected
    opts = dict(threads=1,precision='double',minimum=700,interior_points=0,
                quality='standard',dual_wall=True)
    projector = projected if r['method']=='average' else trace_law.project
    edges = []
    with patch.object(trace_law,'project',projector):
        for q in r['samples']:
            case = inputs('hard',q['inverse'],r['method']=='installed')
            plan = solve(**case,options=opts,progress=None,plan=True)[0]
            assert plan['dof']==q['dof']
            edges.append(plan['target_m'])
    return np.asarray(edges)


def pack(rows):
    cases = {}
    for r in rows:
        cases.update(values(r))
        if (r['level']=='standard' and r['name']=='hard'
                and r['method'] in ('installed','integrated','average')):
            cases[key(r,'target')] = preflight(r)
    np.savez_compressed(RAW,**cases)


def fields(row,raw):
    x = raw[key(row,'x')]
    kind = key(row,'y')
    y = raw[kind] if kind in raw else x
    assert np.isfinite(x).all() and np.isfinite(y).all()
    assert x.shape==y.shape and x.shape[-1]==4
    return x,exchange(y)


def scores(row,x,target,sink):
    p = abs(target).max()
    d = abs(x-target)
    weak = (abs(target)<.01*p)&(abs(target)>p*1.e-12)
    z = abs(target)<=p*1.e-12
    leak = abs(x[z]).max(initial=0.)
    if p==0:
        return f'– | – | – | – | {leak:.5g} | –'
    bound = 1.e-15*p
    db = 20.*np.log10(np.maximum(abs(x),bound)/np.maximum(abs(target),bound))
    main = ~z&~weak
    miss = abs(db)>3.
    if sink:
        args = inputs(row['name'],False)
        for i,j,h in np.argwhere((abs(db)>1)&~z):
            sink.writerow([row['label'],args['azimuths'][i],args['elevations'][j],
                           ('VV','HH','VH','HV')[h],int(weak[i,j,h]),
                           abs(x[i,j,h]),abs(target[i,j,h]),db[i,j,h]])
    worst = abs(db[main]).max()
    other = f'{abs(db[weak]).max():.5g}' if weak.any() else '–'
    good = 100.*np.mean(abs(db[main])<=1.)
    return (f"{good:.3f} | {worst:.5g} | {other} | {(miss&main).sum()}/{(miss&weak).sum()} | "
            f"{leak:.5g} | {d.max()/p:.5g}")


def result(row,raw,sink=None):
    x,y = fields(row,raw)
    rec = row['samples']
    change = abs(x-y).max()
    target = key(row,'exact')
    err = scores(row,x,raw[target],sink) if target in raw else '– | – | – | – | – | –'
    sectors = '/'.join(str(q['sectors']) for q in rec)
    dof = '/'.join(f"{q['dof']:,}" for q in rec)
    residual = max(q['residual'] for q in rec)
    alerts = sum(bool(q['alerts']) for q in rec)
    test = row['name']+(' bi' if row['bi'] else '')
    identity = change/max(abs(x).max(),abs(y).max(),1.e-50)
    if row['name']=='null':
        identity = None
    diff = f'{identity:.4g}' if identity is not None else '–'
    work = (f"| {test} | {row['method']} | {dof} | {sectors} | {row['elapsed']:.3f} | "
            f"{row['work']:.3f} | {row['peak_MiB']:.1f} | {residual:.3g} | {alerts} |")
    score = f"| {test} | {row['method']} | {change:.4g} | {diff} | {err} |"
    return work,score


def detail(level,rows,raw,sink):
    names = [*SPHERES,*CYLINDERS,*BOXES]
    modes = [*MODES,'installed','integrated']
    cases = sorted((r for r in rows if r['level']==level),
                   key=lambda x:(names.index(x['name']),x['bi'],modes.index(x['method'])))
    items = [result(r,raw,sink) for r in cases]
    dual = []
    for r in cases:
        if key(r,'exact') not in raw or key(r,'y') not in raw:
            continue
        reference = exchange(raw[key(r,'exact')])
        label = dict(r,label=r['label']+'_inverse')
        score = scores(label,raw[key(r,'y')],reference,sink)
        dual.append(f"| {r['name']} | {r['method']} | {score} |")
    return [
        '',{'standard':'## Reduced resolution on spheres and boxes',
            'stock':'## Default resolution','fine':'## Fine resolution'}[level],'',
        '| problem | load | duality m | relative | % ≤1 dB | worst dB | weak dB | >3 | leak m | ΔF |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|',
        *(s for _,s in items),'',
        'Exchange the physical control to check every sample from the second solve. '
        'In the angle list these samples have an inverse suffix.','',
        '| inverse problem | load | % ≤1 dB | worst dB | weak dB | >3 | leak m | ΔF |',
        '|---|---|---:|---:|---:|---:|---:|---:|',
        *dual,'',
        '| problem | load | currents | sectors | wall s | CPU s | peak MiB | residual | alerts |',
        '|---|---|---|---|---:|---:|---:|---:|---:|',
        *(t for t,_ in items),'']


def comparison(rows,raw):
    labels = {r['label']:r for r in rows}
    native = [r for r in rows if r['method']=='installed']
    if not native:
        return []
    intro = ['## Check the public option against the integrated load','',
        'Installed uses `dual_wall=true` with the native scalar kernel '
        'for uniform scalar inputs. For the spatial and directional boxes '
        'it uses the production tensor path. Integrated requests exactly '
        'the same option, giving each scalar as a diagonal matrix. '
        'Average is the original tensor experiment, which included '
        'the tangent frame products on all inputs.','',
        'The intended spacing was identical on the reduced hard case. '
        'A minute change after the tangent dot products changed the grid. '
        'Preserve an exactly isotropic input during projection. '
        'Check both wall values. The table uses planning only to recover '
        'the two requested edge lengths in meters.','',
        '| mode | original | inverse | currents |','|---|---:|---:|---:|']
    for mode in ('average','installed','integrated'):
        r = labels.get('hard_mono_standard_'+mode)
        if r and key(r,'target') in raw:
            x,y = raw[key(r,'target')]
            dof = '/'.join(str(s['dof']) for s in r['samples'])
            intro.append(f'| {mode} | {x:.17g} | {y:.17g} | {dof} |')
    table = []
    peaks = {}
    for r in native:
        case = r['name']+(' bi' if r['bi'] else '')
        for mode in ('average','integrated'):
            b = labels.get(r['label'].removesuffix('installed')+mode)
            if b is None:
                continue
            same = ([(q['dof'],q['sectors']) for q in r['samples']]
                    ==[(q['dof'],q['sectors']) for q in b['samples']])
            deltas = []
            fractions = []
            for i,j in zip(fields(r,raw),fields(b,raw),strict=True):
                delta = abs(i-j).max()
                scale = max(abs(i).max(),abs(j).max(),1.e-100)
                if mode=='integrated':
                    assert same and delta<=1.e-13+1.e-10*scale
                deltas.append(delta)
                fractions.append(delta/scale)
            change = max(deltas)
            peaks[mode] = max(peaks.get(mode,0.),change)
            inv = f'{deltas[1]:.4g}' if len(r['samples'])==2 else '–'
            table.append(f"| {r['level']} | {case} | {mode} | "
                         f"{'yes' if same else 'no'} | {deltas[0]:.4g} | {inv} | {max(fractions):.4g} |")
    intro += ['','Compare installed to each other implementation below. '
              'Equal sizes count the unknowns and symmetry sectors for both '
              'solves. The relative column is the larger of the original and '
              'inverse peak-normalized changes across all channels. Require '
              'the integrated result to agree within 1e−13 m plus 1e−10 '
              'of peak even for nearly matched walls.','']
    for name,p in peaks.items():
        intro.append(f'* Largest change against {name} was {p:.5g} m.')
    return intro+['','| level | case | reference | equal sizes | original m | inverse m | relative |',
                  '|---|---|---|---|---:|---:|---:|',*table,'']


def run(files,collect):
    rows = [json.loads(line) for path in files for line in path.read_text().splitlines()]
    assert len({r['label'] for r in rows})==len(rows)
    if collect:
        pack(rows)
    cpu = rows[0]['cpu']
    assert all(r['cpu']==cpu and r['threads']==1 and r['system']=='linux' for r in rows)
    lines = [
        '# Exchange of the electric and magnetic fields on impedance walls','',
        'In air write h = η₀ H, R u = n × u and z = Z/η₀ in a local right-handed '
        'tangent frame. With exp(+jωt), the rotation E′ = h, h′ = −E sends '
        'the opaque wall Eₜ = z R h to a new one with z′ = −R z⁻¹ R. '
        'For scalars this is 1/z. Directions in GRIM point outwards, giving '
        'opposite signs for incident and outgoing magnetic fields in a fixed '
        'V,H frame. The transformed field in VV, HH, VH, HV order must therefore '
        'be (−HH, −VV, HV, VH). This is an identity on complex amplitudes, '
        'including the origin phase, at each look. It allows backscatter on '
        'an asymmetric body even for z = 1.','',
        'Use the [integrated tensor load](../fullwave/trace_law.py) for the '
        'three trials. Ordinary sets the auxiliary zᵢ to z + 0.25 ‖z‖F I / √2. '
        'Average keeps half that local matrix and adds half the transformed '
        'one evaluated at z′. For blocks (A, B, Bᵀ, D) the transformation '
        'is (−D, Bᵀ, B, −A). Add these **before** factoring the full system. '
        'Resistive takes zᵢ = √|det z| I, a positive scalar. It inverts under '
        'exchange. Each construction leaves the same exterior boundary '
        'condition at the continuum level. Both alternatives should preserve '
        'the exchange exactly on a common mesh with identical spaces for '
        'electric and magnetic currents. The identity alone cannot establish '
        'physical accuracy.','',
        'Test the two impedances in separate solves, except at the self-dual '
        'null and cube. Use the maximum discrepancy after exchanging the '
        'second solution, in meters and relative to the larger peak. Compare '
        'the **first** solve to an independent control where available. '
        'Take one peak per problem across all polarizations. Score finite '
        'fields through −40 dB, then weaker samples. Give the number above '
        '3 dB in each group, leakage at reference zeros in meters and the '
        'largest complex difference over peak (ΔF). Only absolute leakage '
        'applies to null. Find every finite error above 1 dB in '
        '[the angle list](wall_exchange_misses.csv) and both solutions in '
        '[the arrays](wall_exchange.npz).','',
        'Spheres have radius 0.1 m at 1.3091 GHz. Use a partial-wave series '
        'for the analytic solution. The names and normalized z values follow.','',
        '| problem | real z | imaginary z |','|---|---:|---:|',
        *(f'| {name} | {v.real:.9g} | {v.imag:.9g} |' for name,v in SPHERES.items()),'',
        'For opaque, inductive and capacitive use the sharp cylinder and '
        'the independent [GHOST controls](ghost_control.jsonl) at 1.4 GHz. '
        'The translated rectangular box tests at 0.8 GHz have no independent '
        'control. Cube is its matched wall, pair a uniform complex wall, '
        'tensor three pairs of anisotropic faces and radial a smooth positional '
        'variation. Bi fixes the transmitter at 28°, −10°. All other runs are '
        'monostatic. See [the definitions](../checks/wall_duality.py).','',
        f'Linux x64, {cpu}, one low-priority worker and one BLAS thread per '
        'case, shared four-core quota. Double precision, no interior probes. '
        'The first group uses standard quadrature and a reduced minimum of '
        '700 on spheres and 192 on boxes. Cylinders retain the default '
        'resolution. Stock and fine omit the minimum override. A fresh '
        'process per row. Totals span both solves if present. Report '
        'process peak RSS, the worst relative residual and how many solves '
        'issued alerts. Differences in CPU time include changes in host load.']
    with np.load(RAW,allow_pickle=False) as raw,TABLE.open('w',encoding='ascii',newline='') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow(['test','azimuth','elevation','channel','weak','solution_m','control_m','error_dB'])
        for level in dict.fromkeys(r['level'] for r in rows):
            lines.extend(detail(level,rows,raw,writer))
        lines.extend(comparison(rows,raw))
    lines += ['## Reproduce from the tool directory','','```bash',
              'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
              'mkdir -p scratch',
              'for n in opaque inductive capacitive; do',
              '  python -m checks.ghost_compare "$n" --prepare || exit',
              'done']
    for path in files:
        lines.append('(')
        for row in (json.loads(line) for line in path.read_text().splitlines()):
            level = row['level']
            flags = f' --level {level}'+(' --bi' if row['bi'] else '')
            lines.append(f"  nice -n 19 python -m checks.wall_duality {row['name']} "
                         f"{row['method']}{flags} || exit")
        lines.append(f') >{path.as_posix()}')
    lines += ['python -m checks.wall_duality_report --collect '+' '.join(p.as_posix() for p in files),
              '```','']
    (ROOT/'EXCHANGE.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+',type=Path)
    p.add_argument('--collect',action='store_true')
    run(**vars(p.parse_args()))
