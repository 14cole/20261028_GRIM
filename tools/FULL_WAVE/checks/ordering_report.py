"""Audit analytic geometry and common-frequency controls for joined assemblies."""
from argparse import ArgumentParser
from pathlib import Path
import csv

import numpy as np

from .metrics import score
from .ordering import COUNTS
from .rocket_report import read


ROOT = Path('results')


def field(r,key):
    x = np.asarray(r[key]).view(complex)
    assert x.shape==(48,4) and np.isfinite(x).all()
    return x


def checked(r):
    assert r['case']=='exterior' and r['fields']
    x,y = field(r,'solution'),field(r,'reference')
    s = score(x,y)
    for k in ['worst_dB','weak_worst_dB','relative_complex_peak']:
        np.testing.assert_allclose(s[k],r['error'][k],atol=1.e-12)
    return s


def write(canonical=False,external=False):
    files = ['initial','fixed','field_initial','field_fixed','paired']
    if canonical:
        files.append('canonical')
    if external:
        files.append('external')
    raw = {f:read(ROOT/f'order_{f}.jsonl') for f in files}
    cpu, = {r['cpu'] for group in raw.values() for r in group}
    assert all(r['threads']==1 and r['system']=='linux' for group in raw.values() for r in group)
    lines = ['# Metal contacts in a shuffled STL','',
        f'Linux x64, {cpu}, one low-priority worker on a shared four-core quota. '
        'Use 43 mm cubical blocks, an offset origin, rigid rotations and deterministic '
        'face permutations with randomly reversed normals. Blocked stores consecutive '
        'outward shells. Shuffled mixes anonymous triangles. Labeled mixes the triangles '
        'and retains a block label per cell. Each label here denotes the same metal. '
        'The geometric reference is the rectangular envelope of each assembly.','',
        '| Name | Counts along x, y, z | Additional geometry |','|:---|:---|:---|']
    desc = {'fan':'Divide one side of a shared face into four triangles',
            'opposite':'Opposite face diagonals','partition':'Alternate both changes',
            'shell':'Remove the central cube, leaving a sealed cavity'}
    for k,dims in COUNTS.items():
        lines.append(f"| {k} | {' × '.join(map(str,dims))} | {desc.get(k,'–')} |")
    lines += ['','Invalid cases touch only at a point or line, lack an exterior triangle '
        'or contain a duplicated flap extending beyond the metal. Require one closed '
        'component with relative area and volume errors below 1e−9 on valid cases. '
        'Run four seeds per input. Odd seeds rotate the assembly. In the discovery '
        'sweep the transform is drawn after the permutation and can vary between modes. '
        'The paired experiment below holds it fixed. Times sum the geometry calls '
        'in each group. Peak resident MiB includes earlier tests in that process. '
        '[Original geometry](order_initial.jsonl), [revised geometry](order_fixed.jsonl).','',
        '| Stage | Mode | Valid | Refused valid | Wrong accepted | Invalid | Refused invalid | '
        'Max area error | Max volume error | s | MiB |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for tag in ('initial','fixed'):
        rows = raw[tag]
        assert len(rows)==144
        for mode in ['blocked','shuffled','labeled']:
            a = [r for r in rows if r['mode']==mode]
            ok = [r for r in a if r['valid']]
            invalid = [r for r in a if not r['valid']]
            tested = [r for r in ok if r['case']=='exterior']
            wrong = sum(max(r['area_error'],r['volume_error'])>=1.e-9 or r['components']!=1 for r in tested)
            refused = sum(r['case']=='refused' for r in invalid)
            assert len(a)==48 and len(ok)==28 and len(invalid)==20
            if tag=='fixed':
                assert not wrong and len(tested)==28 and refused==20
            def peak(k):
                return f'{max(r[k] for r in tested):.5g}' if tested else '–'
            lines.append(f"| {tag} | {mode} | {len(ok)} | {len(ok)-len(tested)} | {wrong} | "
                         f"{len(invalid)} | {refused} | {peak('area_error')} | {peak('volume_error')} | "
                         f"{sum(r['seconds'] for r in a):.4f} | {max(r['peak_MiB'] for r in a):.1f} |")
    lines += ['','## Complex fields','',
        'Use a 0.83 GHz sweep at 24 azimuths, elevations 11° and 38°, all four channels, '
        'minimum 320. Remesh the assembly and a single rectangular box independently. '
        'The box uses the same solver and can have its own error. The two times are '
        'complete solves including input preparation. Use the peak of all control channels '
        'at this frequency, a −40 dB floor and a numerical log floor at −300 dB. '
        'Complex is the largest absolute difference divided by that peak. '
        '[Original](order_field_initial.jsonl), [revised](order_field_fixed.jsonl), '
        '[all samples](order_errors.csv).','',
        '| Stage | Case | Mode | Seed | DOF | s | Box s | MiB | Alerts | ≤1 dB | >3 dB | Worst dB | '
        'Weak | Weak >3 | Weak dB | Complex |',
        '|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    waves = [('initial',r) for r in raw['field_initial']]+[('fixed',r) for r in raw['field_fixed']]
    assert len(waves)==18
    with (ROOT/'order_errors.csv').open('w',encoding='ascii',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['stage','name','mode','seed','az_deg','el_deg','pol','signed_dB','weak','complex_error_m'])
        for stage,r in waves:
            s = checked(r)
            x,y = field(r,'solution'),field(r,'reference')
            p = abs(y).max()
            db = 20*np.log10(np.maximum(abs(x),1.e-15*p)/np.maximum(abs(y),1.e-15*p))
            for (i,j),v in np.ndenumerate(db):
                writer.writerow([stage,r['name'],r['mode'],r['seed'],(i//2)*15,(11,38)[i%2],
                    ('VV','HH','VH','HV')[j],v,int(abs(y[i,j])<.01*p),abs(x[i,j]-y[i,j])])
            lines.append(f"| {stage} | {r['name']} | {r['mode']} | {r['seed']} | {r['dof']} | "
                f"{r['solve_s']:.4f} | {r['reference_s']:.4f} | {r['peak_MiB']:.1f} | {len(r['alerts'])} | "
                f"{s['pct_1dB']:.2f}% | {s['over_3dB']} | {s['worst_dB']:.4f} | "
                f"{s['looks']-s['above_floor']} | {s['weak_over_3dB']} | {s['weak_worst_dB']:.4f} | "
                f"{s['relative_complex_peak']:.5g} |")
    for tag in files[4:]:
        group = raw[tag]
        assert len(group)==30 and all(r['same_rotation'] for r in group)
        lines += ['',f"## Same rigid transforms, {tag}",'',
            'For each seed require an identical single-box reference for all input orders. '
            'Compare shuffled and labeled solutions to the blocked one. Give worst dB differences '
            'in band and below, and maximum absolute change in meters. The final columns '
            'compare all three solutions against the independently meshed box. '
            f'[Fields and resource use](order_{tag}.jsonl).','',
            '| Case | Seed | Shuffled dB | Weak | Labeled dB | Weak | ΔF m | Box dB | Box weak dB |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for r in group:
            if r['mode']!='blocked':
                continue
            three = [a for a in group if a['seed']==r['seed'] and a['name']==r['name']]
            assert [a['mode'] for a in three]==['blocked','shuffled','labeled']
            assert all(a['reference']==r['reference'] for a in three)
            measured = [checked(a) for a in three]
            x,y,z = [field(a,'solution') for a in three]
            q,u = score(y,x),score(z,x)
            largest = max(abs(x-y).max(),abs(x-z).max())
            if tag=='external':
                assert largest==0.
            lines.append(f"| {r['name']} | {r['seed']} | {q['worst_dB']:.5g} | {q['weak_worst_dB']:.5g} | "
                f"{u['worst_dB']:.5g} | {u['weak_worst_dB']:.5g} | {largest:.5g} | "
                f"{max(a['worst_dB'] for a in measured):.5g} | {max(a['weak_worst_dB'] for a in measured):.5g} |")
    lines += ['','## Repeat in tools/FULL_WAVE','',
        'Use `5a9ed17` for initial and field_initial. Use `cf17bca` for fixed, field_fixed '
        'and paired. Canonical at `a129bc6` sorts joined triangles and removes artificial PEC seams. '
        'External also determines the alignment after contact recovery. '
        'Restore records to the same paths '
        'after changing revisions. Each invocation gets a new process.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1']
    command = 'nice -n 19 python -m checks.ordering'
    for tag in files:
        if tag.startswith('field'):
            lines += ['(',f'  {command} blocked shell --fields --seeds 816 817 || exit']
            if tag=='field_fixed':
                lines += [f'  {command} shuffled pair long brick fan opposite partition shell --fields --seeds 816 817 || exit']
            lines += [f') >results/order_{tag}.jsonl']
        else:
            paired = tag in ('paired','canonical','external')
            modes = 'blocked shuffled labeled' if paired else 'shuffled blocked labeled'
            extra = ' pair opposite partition brick shell --same-rotation --fields --seeds 817 819' if paired else ''
            lines += [f'for mode in {modes}; do',f'  {command} "$mode"{extra} || exit',f'done >results/order_{tag}.jsonl']
    lines += ['python -m checks.ordering_report'+(' --canonical' if canonical else '')+(' --external' if external else ''),'~~~','']
    (ROOT/'ORDERING.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--canonical',action='store_true')
    p.add_argument('--external',action='store_true')
    write(**vars(p.parse_args()))
