"""Inspect all meridian and mirror probes against the independent GHOST fields."""
from argparse import ArgumentParser
from pathlib import Path
import csv

import numpy as np

from .compete_report import restore
from .ghost_compare import misses
from .metrics import score
from .pool_report import block,store
from .rim_compete import THETA
from .rocket_report import read

ROOT = Path('results')
CSV = ROOT/'straight_fields.csv'


def parse(files):
    records = []
    for f in files:
        for r in read(f):
            if 'strips' in r:
                r['tag'] = 'line-'+r['method']+'-'+format(r['spacing'],'g')
                r['group'] = 'line'
            else:
                assert r['tag'].startswith('mirror-')
                r['group'] = 'mirror'
            records.append(r)
    assert len(set(map(block,records)))==len(records)
    return records


def fields(rows,collect):
    usable = [r for r in rows if r['case']!='refused']
    if collect:
        store(CSV,usable)
    arrays = {}
    with CSV.open(encoding='ascii',newline='') as f:
        rd = csv.reader(f)
        next(rd)
        for name,theta,*values in rd:
            group = arrays.setdefault(name,[])
            assert float(theta)==THETA[len(group)]
            group.append([float(y) for y in values])
    arrays = {key:np.array(data).view(complex) for key,data in arrays.items()}
    assert set(arrays)==set(map(block,usable))
    ref = restore()
    with (ROOT/'straight_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','theta_deg','channel','test_minus_GHOST_dB','below_minus40','absolute_error_m'])
        for r in usable:
            x = arrays[block(r)]
            assert x.shape==(len(THETA),4)
            y = ref[r['key'],'reference']
            val = score(x[:,:2],y)
            for k in ['pct_1dB','weak_over_3dB','over_3dB','worst_dB','weak_worst_dB','relative_complex_peak']:
                np.testing.assert_allclose(r[k],val[k],rtol=1.e-10,atol=1.e-12)
            r['cross_m'] = float(abs(x[:,2:]).max())
            r['relative_cross'] = r['cross_m']/float(abs(y).max())
            for d in misses(x[:,:2],y,THETA):
                w.writerow([block(r),d['theta'],d['channel'],d['signed_dB'],int(d['weak']),d['delta_m']])
    return usable


def write(files,collect):
    records = parse(files)
    active = fields(records,collect)
    host, = {(r['cpu'],r['threads'],r['system']) for r in records}
    out = ['# Redundant CAD rings and spurious cross-polar fields','',
           f'{host[2].capitalize()} x64 on {host[0]}, {host[1]} native and BLAS threads, '
           'four-core quota. One process per case. Use the same standard targets, material laws '
           'and circular GHOST controls as [COMPETE](COMPETE.md). These are full 3-D solves '
           'on polygonal wedges with 80 input sides. Azimuth zero is a mirror plane. '
           'Take 145 directions through the poles. The angular error refers to the circular '
           'control and includes the difference between polygon and circle. The copolar floor '
           'is −40 dB relative to the joint reference peak. Keep [all amplitudes](straight_fields.csv) '
           'and [every copolar change over 1 dB](straight_misses.csv).','',
           '## Overresolved straight edges','',
           'Subdivide each original meridian segment uniformly at a specified maximum edge length. '
           'Each sample makes another circumferential strip in the input. Raw preserves this sampling. '
           'Trial first replaces a path by one straight segment when successive displacements '
           'have positive dot product, every interior vertex has degree two away from the axis '
           'and both incident labels agree. Keep poles, material changes, corners and junctions. '
           'Require local and whole-path deviations at most 256 times double precision machine '
           'epsilon times the largest meridian extent. Also require a monotone projection over '
           'at least three original strips with at least 1.5 times the needed segment count. '
           'The normal wavelength and grading rules then apply.','',
           '| Shape | Method | GHz | Input mm | CAD faces | Strips in | Strips out | Chains | Largest deviation m |',
           '|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in active:
        if r['group']=='line':
            q = r['details']['rings']
            out.append(f"| {r['key']} | {r['method']} | {r['ghz']:g} | {r['spacing']*1000:g} | "
                       f"{r['triangles']:,} | {r['strips']} | {q.get('mesh_strips',r['strips'])} | "
                       f"{q.get('chains',0)} | {q.get('maximum_deviation_m',0.):.4g} |")
    if any(r['group']=='mirror' for r in records):
        out += ['','## Symmetry of the triangular supports','',
                'Original alternates the diagonal from one meridian interval to the next. '
                'It preserves cyclic symmetry and can break mirror symmetry. Paired reflects '
                'the alternate wedges through their bisectors. The face count stays constant '
                'and the rotational group order halves. Centers replaces both triangles '
                'of a trapezoid with four triangles about their common centroid. '
                'Keep pole fans. The full rotational symmetry remains. The last two methods '
                'verify a material-preserving face permutation through a meridian ray. '
                'The symmetry checks are included in their times. None of the trials sets '
                'a scattered amplitude to zero after the solve. Each uses the shared BLAS '
                'dispatch from [POOL](POOL.md). Brief lower-priority geometry tests ran '
                'during the large disk trials.']
        if any(r['tag']=='mirror-public' for r in records):
            out += ['','Public builds the four triangles directly in the solver with '
                    '`mirror_rings=true`. Centers first builds the ordinary mesh and '
                    'splits its diagonals in a separate pass. It also checks the entire '
                    'permutation after that split. Expect a different face order.']
    out += ['','## Cost and leakage','',
            'Wall s covers mesh preparation and all field evaluations. MiB is peak process RSS. '
            'Rows per mode gives the width of each factor. Count sectors before discarding '
            'unexcited modes. Cross is the largest VH or HV in meters, with its fraction of the '
            'co-polar GHOST peak. A small linear residual can coexist with symmetry leakage.','',
            '| Run | Currents | Sectors | Rows per mode | s | CPU s | MiB | Residual | Cross m | Cross / peak |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in active:
        q = r['details']
        out.append(f"| {block(r)} | {q['dof']:,} | {q['sectors']} | {q['rows']:,} | {r['wall_s']:.3f} | "
                   f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {q['relative_residual']:.3g} | "
                   f"{r['cross_m']:.4g} | {r['relative_cross']:.4g} |")
    out += ['','## Accuracy against GHOST','',
            '| Run | Through floor | Within 1 dB | >3 | Worst dB | Weak >3 | Weak dB | ΔF / peak |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in active:
        out.append(f"| {block(r)} | {r['above_floor']} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | "
                   f"{r['worst_dB']:.4g} | {r['weak_over_3dB']} | {r['weak_worst_dB']:.4g} | "
                   f"{r['relative_complex_peak']:.4g} |")
    public = [r for r in active if r['tag']=='mirror-public']
    if public:
        count = sum(r['above_floor'] for r in public)
        weak = sum(r['looks'] for r in public)-count
        out += ['',f"The public option ran {len(public)} cases. "
                f"The worst of {count:,} samples through the floor differed by "
                f"{max(r['worst_dB'] for r in public):.4f} dB. Among {weak} weaker samples "
                f"the worst difference was {max(r['weak_worst_dB'] for r in public):.4f} dB. "
                f"The maximum cross-polar leakage was {max(r['cross_m'] for r in public):.4g} m. "
                'Every case is a rotational shape with a principal mirror cut. A small cross '
                'field in that cut cannot establish accuracy at other angles or validate '
                'strong surface waves. The diagnostic alerts below still apply.']
    notes = []
    for r in records:
        if r['case']=='refused':
            notes.append(f"* {block(r)} stopped after {r['seconds']:.3f} s and "
                         f"{r['peak_MiB']:.1f} MiB with no fields. {r['reason']}")
        else:
            notes.extend(f"* {block(r)}. {msg}" for msg in r['details']['alerts'])
    out += ['','## Alerts and refusals','',*(notes or ['No alerts recorded.']),'',
            '## Reproduce','',
            'Use Bash from tools/FULL_WAVE. Restore the GHOST controls from the stored complex '
            'fields. For the independent calculations see [COMPETE](COMPETE.md). To rebuild the '
            'comparison using stored fields only, run the final command without `--collect`.','',
            '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
            'python -m checks.restore_rings']
    for file in files:
        out.append('(')
        for r in parse([file]):
            if r['group']=='line':
                cmd = f"checks.straight {r['key']} {r['spacing']:g} {r['method']}"
            else:
                cmd = f"checks.dihedral {r['key']} {r['tag'].removeprefix('mirror-')}"
            out.append('  python -m '+cmd+' || exit')
        out.append(') >'+file)
    out += ['python -m checks.ring_geometry_report --collect '+' '.join(files),'~~~','']
    (ROOT/'STRAIGHT.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
