"""Separate reciprocal algebra, local paired splits and global mesh changes."""
from argparse import ArgumentParser
import csv
import json
from pathlib import Path

import numpy as np

from .cut_report import name
from .large_pec import collect,load
from .rocket_report import read
from .rocket_suite import detail


ROOT = Path('results')
FIELDS = 'mesh_layer_fields.csv'


def tag(r):
    if r.get('strong_rules'):
        return 'rules'
    if r['options'].get('rank_tolerance')==2.e-6:
        return 'tight'
    if 'cap_ratio' in r:
        return f"cap{r['cap_ratio']:g}"
    return Path(r['save']).stem.split('-rocket-')[0].removeprefix('layer-')


def write(files,store):
    coarse, = read(ROOT/'layer_survey.jsonl')
    split, = [r for r in read(ROOT/'cut_runs.jsonl') if r.get('kind')=='layer' and r['threshold']==768]
    cases = {'earlier':coarse,'cap1.85':split}
    for file in files:
        for r in read(file):
            assert tag(r) not in cases
            cases[tag(r)] = r
    complete = {k:r for k,r in cases.items() if r['case']!='refused'}
    if store:
        collect({k:r for k,r in complete.items() if k not in ('earlier','cap1.85')},FIELDS)
    vals = {k:load(k,FIELDS) for k in complete if k not in ('earlier','cap1.85')}
    vals['earlier'] = load('layer-survey-rocket-1.5','cut_fields.csv')
    vals['cap1.85'] = load(name(split),'cut_fields.csv')
    out = ['# Sensitivity of a resolved 2 mm coating on fins','',
           f"Linux x64, {coarse['cpu']}, four native and BLAS workers on a four-core quota. One fresh "
           'process for each 1.5 GHz sweep of 360 equatorial azimuths. Unit-amplitude incidence on the '
           '100 inch GRIM assembly rocket with a PEC core and a 2 mm layer of εr = 2.72 − 0.08j, '
           'μr = 1.15 − 0.02j. The generator here accepts ideal sharp miters as long as 12 layer '
           'thicknesses. The normal default would reject that geometry. The [miter tests](MITER.md) '
           'explain the reason. The wall time includes mesh and sweep. MiB is peak RSS through '
           'the solve. The earlier case shared the CPU with other work. The local cap tests '
           'overlapped short, lower-priority data and meshing checks. The standard run and '
           'later controls overlapped short, lower-priority unit tests and numerical checks.','',
           '## Hold the piecewise planar geometry fixed','',
           'Start with the original edge order and the same survey surface. After calculating '
           'the paired offsets, bisect any long edge of either surface on both. Use the same '
           'midpoint interpolation of the vertex displacement and complete pairs of marked '
           'edges so each triangle has zero, one or three splits. The cap is a multiple of the '
           'target edge in the material. A split preserves every original plane. Earlier predates '
           'the paired splits. Cap1.85 is the original [packed diagonal run](CUTS.md) with the '
           'ordinary limit. Cap3.5 tests the later implementation with a loose enough cap to '
           'avoid splitting. The first series uses compressed symmetric factors with a local target of 1e−5. '
           'Changing quality from survey would also change the original surface mesh. '
           'The interior points can differ between meshes.','',
           '| Run | Quality | Currents | s | MiB | Residual | Interior max | Cross m | Subdivision |',
           '|:---|:---|---:|---:|---:|---:|---:|---:|:---|']
    for key,r in cases.items():
        assert r['cpu']==coarse['cpu'] and r['threads']==4 and r['ghz']==1.5
        if key not in vals:
            out.append(f"| {key} | refused | – | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | – | – | – | {r['reason']} |")
            continue
        d = r['details']
        note = ' / '.join(q for q in d['notes'] if 'paired edge midpoints' in q or 'paired diagonal' in q)
        wall = r.get('wall_s',r['seconds'])
        v = vals[key]
        assert v.shape==(360,4)
        out.append(f"| {key} | {r['options']['quality']} | {d['dof']:,} | {wall:.2f} | "
                   f"{r['peak_MiB']:.1f} | {d['relative_residual']:.4g} | "
                   f"{d['interior']['max_field']:.4g} | {abs(v[:,2:]).max():.4g} | {note or 'None'} |")
        if 'worst_dB' in r:
            sc = detail(v,vals['earlier'])
            for k in ('worst_dB','weak_worst_dB','relative_complex_peak'):
                np.testing.assert_allclose(sc[k],r[k],atol=1.e-11)
    out += ['','## Complete angular checks','',
            'Compare every unique pair. The second run supplies the joint co-polar peak and '
            'the error denominator. Weak is below −40 dB. The two cross-polar channels vanish '
            'by symmetry on this cut. See the [new fields](mesh_layer_fields.csv), '
            '[historical fields](cut_fields.csv) and [all differences above 1 dB](mesh_layer_misses.csv). '
            'A large difference does not establish which mesh is closer to the physical solution. '
            'Swapping the run and the control can move a sample across the reporting floor.','',
            '| Run | Versus | Through | Within 1 dB | >3 | Worst dB | Az, channel | Weak >3 | Weak dB | ΔF / peak |',
            '|:---|:---|---:|---:|---:|---:|:---|---:|---:|---:|']
    with (ROOT/'mesh_layer_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','control','az_deg','channel','test_minus_control_dB','below_minus40','absolute_error_m'])
        for j,base in enumerate(complete):
            y = vals[base]
            for k in list(complete)[j+1:]:
                x = vals[k]
                s = detail(x,y)
                out.append(f"| {k} | {base} | {s['above_floor']} | {s['pct_1dB']:.2f}% | "
                           f"{s['over_3dB']} | {s['worst_dB']:.6g} | {s['worst_az']}° {s['channel']} | "
                           f"{s['weak_over_3dB']} | {s['weak_worst_dB']:.6g} | {s['relative_complex_peak']:.5g} |")
                a,b = abs(x[:,:2]),abs(y[:,:2])
                change = 20*np.log10(np.maximum(a,1.e-15*b.max())/np.maximum(b,1.e-15*b.max()))
                for i,c in zip(*np.nonzero(abs(change)>1)):
                    w.writerow([k,base,i,['VV','HH'][c],change[i,c],int(b[i,c]<.01*b.max()),abs(x[i,c]-y[i,c])])
    if 'standard' in vals:
        a = detail(vals['standard'],vals['earlier'])
        b = detail(vals['standard'],vals['cap1.85'])
        out += ['','## Interpreting the change of size','',
                f"The standard run moved {a['over_3dB']} co-polar samples by over 3 dB "
                f"through the earlier floor. The largest change was {a['worst_dB']:.3f} dB. "
                f"Using the revised survey basis as denominator instead gives {b['over_3dB']} "
                f"misses and {b['worst_dB']:.3f} dB. The higher global resolution changes "
                'the sampled miter field and both approximating surfaces. Local bisections '
                'alone cannot test this effect. The small residual and interior maximum in '
                'the standard run are insufficient to accept this geometry. Require an '
                'independent coating description at the sharp tip and a refinement study.']
    if 'rules' in vals or 'tight' in vals:
        out += ['','## Integration and factor controls','',
                'Both tests start from cap1.85 with the same paired splits. Rules selects the '
                'higher interaction quadrature without changing mesh, factor tolerance, '
                'clearances or excitation settings. Tight uses the original quadrature, '
                'double precision, direct right-hand sides and a local factor target of 2e−6. '
                'These are checks of sensitivity. Neither supplies an exact field.','']
        for k in ('rules','tight'):
            if k in vals:
                assert complete[k]['details']['dof']==split['details']['dof']
                a = detail(vals[k],vals['cap1.85'])
                out.append(f"* {k.capitalize()} moved {a['over_3dB']} through-floor samples by over "
                           f"3 dB. The worst changes were {a['worst_dB']:.5g} dB through the "
                           f"floor and {a['weak_worst_dB']:.5g} dB below it.")
    if 'closer' in vals and 'standard' in vals:
        a = detail(vals['closer'],vals['standard'])
        out += ['','## A second global refinement','',
                'Closer uses the standard interaction rules with a shorter side target and '
                'stronger edge grading. This changes the miter geometry again. Relative to '
                f"standard, {a['over_3dB']} samples change by over 3 dB through its floor "
                f"with worst change {a['worst_dB']:.4g} dB. The worst weak change is "
                f"{a['weak_worst_dB']:.4g} dB. The worst through-floor look is "
                f"{a['worst_az']}° {a['channel']}. This long-miter case remains unresolved. "
                'The much smaller fixed-surface changes under integration and factor tests '
                'do not account for the error introduced by changing the mesh and tip.']
    out += ['','## Alerts','']
    for k,r in complete.items():
        for text in r['details']['alerts']:
            out.append(f'* {k}. {text}')
    out += ['','## Reproduce','',
            'Use the full GRIM checkout. The first two stored controls are in [CUTS](CUTS.md) '
            'and [COATING](COATING.md). The earlier array is needed for the online comparisons. '
            'Restore it directly from the committed CSV. To use only committed data run the final '
            'command without `--collect`.','',
            '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
            'python -c "from checks.large_pec import load; import numpy as np; '
            "np.save('scratch/layer-survey-rocket-1.5.npy',load('layer-survey-rocket-1.5','cut_fields.csv'))\""]
    for file in files:
        out += ['(']
        for r in read(file):
            cmd = ('checks.miter_control --cap '+str(r['cap_ratio'])) if 'cap_ratio' in r else 'checks.legacy_measure'
            if r.get('strong_rules'):
                cmd += ' --strong'
            settings = json.dumps(r['options'],separators=(',',':'))
            model = json.dumps(r['model'],separators=(',',':'))
            out.append(f"  python -m {cmd} rocket {r['ghz']:g} --options '{settings}' --model '{model}' "
                       f"--compare {r['comparison']} --save {r['save']} || exit")
        out.append(') >'+file)
    out += ['python -m checks.layer_mesh_report --collect '+' '.join(files),'~~~','']
    (ROOT/'MESH_LAYER.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('files',nargs='+')
    parser.add_argument('--collect',action='store_true',dest='store')
    write(**vars(parser.parse_args()))
