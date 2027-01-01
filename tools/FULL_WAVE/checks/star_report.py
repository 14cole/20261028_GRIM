"""Shape reactions scored from all four complex fields and asymmetric controls."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import csv
import json

import numpy as np

from fullwave.refinement import motion_values
from .audit import require
from .repeated import package,field
from .star_cases import AZ,EL,CASES
from .star_motion import MODES
from .star_reference import get,score,ROOT,STORAGE


ARCHIVE = ROOT/'star_motion.npz'
MISSIONS = ['tiny4','mid4','tiny3','mid3','standard4']


def read(file):
    rows = [json.loads(s) for s in (ROOT/f'star_{file}.jsonl').read_text(encoding='utf8').splitlines()]
    require([r['name'] for r in rows]==list(CASES),'Missing analytic body')
    for r in rows:
        require(r['grid']+str(r['depth'])==file.replace('plan',''),'Inconsistent case settings')
    return rows


def archive(rows):
    saved = {}
    for r in rows:
        tag = r['label']
        with np.load(Path('scratch')/f'motion-{tag}.npz') as f:
            for key in MODES:
                saved[tag+'_'+key] = f[key]
    package(ARCHIVE,saved)


def trial(r,ref,values,counts,writer,alarms):
    tag = r['label']
    n = r['name']
    label = r['grid']+str(r['depth'])
    y,old = get(ref,n),get(ref,n,16)
    raw = field(values,tag+'_field')
    require(raw.shape==y.shape,'Wrong grid')
    d = r['details']
    h = r['delta_h']
    row = (f"| {tag} | {r['ghz']:g} | {d['dof']:,} | {r['seconds']:.3f} | "
           f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {r['extra_s']:.3f} | {r['min_cos']:.4g} | "
           f"{1.e6*h['facet']:.5g} | {1.e6*h['patch']:.5g} |")
    grid,lines = {},[]
    flags = {}
    obs = d['geometry_sensitivity']
    x = raw.reshape(len(AZ),len(EL),4)
    flag,_ = motion_values(x,d,(AZ,EL),obs['electrical_radius'],True)
    require(int(flag.sum())==obs['final']['count'],'Advisory disagrees with actual run')
    flags['existing'] = flag.reshape(raw.shape)
    for key in MODES:
        v = field(values,tag+'_'+key)
        f = raw if key=='field' else raw+v
        require(np.isfinite(f).all(),'Nonfinite trial field')
        for k,t in r['changes'][key].items():
            np.testing.assert_allclose(score(f,old)[k],t,rtol=1.e-8,atol=1.e-10)
        s = score(f,y)
        db,main,weak = (s[k][:,0] for k in ('db','main','weak'))
        change = np.abs(f-raw)
        alert = change > (1.-10.**(-3./20.))*abs(f)
        grid[key] = db,abs(f-y),alert
        if key in ('facet','patch'):
            flags[key] = change>(1.-10.**(-3./20.))*abs(raw)
        for region,mask in [('main',main),('weak',weak)]:
            summary = counts[label,region,key]
            bad = abs(db)>3.
            initial = abs(grid['field'][0])>3.
            good = abs(db)<=1.
            summary['number'] += int(mask.sum())
            for k,test in dict(good=good,bad=bad,saved=initial&~bad,added=bad&~initial,
                                silent=bad&~alert,false=good&alert).items():
                summary[k] += int((mask&test).sum())
            summary['worst'] = max(summary['worst'],float(abs(db[mask]).max(initial=0.)))
            summary['complex'] = max(summary['complex'],s['peak'])
        lines.append(f"| {tag} | {key} | {main.sum()} | {s['pct']:.3f} | {s['off']} | "
                     f"{s['band']:.5g} | {weak.sum()} | {s['missed']} | {s['dark']:.5g} | "
                     f"{s['peak']:.5g} | {s['leak']:.5g} |")
    flags['either'] = flags['patch']|flags['existing']
    obs = abs(grid['field'][0])
    for method,bits in flags.items():
        for region,mask in [('main',main),('weak',weak)]:
            summary = alarms[label,region,method]
            for metric,condition in dict(total=mask,flags=bits,good=obs<=1.,bad=obs>3.,
                                         false=bits&(obs<=1.),silent=~bits&(obs>3.)).items():
                summary[metric] += int((mask&condition).sum())
            summary['worst'] = max(summary['worst'],float(obs[mask&~bits].max(initial=0.)))
    keep = np.any([abs(u[0])>1. for u in grid.values()],axis=0)
    for i,j in np.argwhere((main|weak)&keep):
        writer.writerow([tag,AZ[i//len(EL)],EL[i%len(EL)],('VV','HH','VH','HV')[j],
                         int(weak[i,j]),abs(y[i,j]),*[v[a][i,j] for a in range(3) for v in grid.values()],
                         *[int(b[i,j]) for b in flags.values()]])
    return row,lines


def run(collect):
    rows = sum([read(x) for x in MISSIONS],[])
    cpu, = {r['cpu'] for r in rows}
    require(all(r['threads']==1 and r['system']=='linux' for r in rows),'Unexpected platform')
    plans = read('standard4plan')
    for target,row in zip(plans,read('standard4'),strict=True):
        require(target['details']['dof']==row['details']['dof'],'Standard grid changed from plan')
    if collect:
        archive(rows)
    counts = defaultdict(lambda:defaultdict(int))
    summary,cost,fields,alarms = [],[],[],defaultdict(lambda:defaultdict(int))
    with np.load(STORAGE) as ref,np.load(ARCHIVE) as v,\
            (ROOT/'star_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['case','az_deg','el_deg','channel','weak','truth_m',
                    *[s+'_'+unit for unit in ('dB','err_m','warn') for s in MODES],
                    'existing','facet','patch','either'])
        for r in rows:
            m,a = trial(r,ref,v,counts,w,alarms)
            cost.append(m)
            fields.extend(a)
    for (label,area,key),q in counts.items():
        summary.append(f"| {label} | {area} | {key} | {q['number']} | {100*q['good']/q['number']:.3f} | "
                       f"{q['bad']} | {q['saved']} | {q['added']} | {q['silent']} | {q['false']} | "
                       f"{q['worst']:.5g} | {q['complex']:.5g} |")
    print('\n'.join(summary))
    alerts = []
    for (label,area,key),q in alarms.items():
        alerts.append(f"| {label} | {area} | {key} | {q['total']} | {q['good']} | "
                      f"{q['bad']} | {q['flags']} | {q['false']} | {q['silent']} | {q['worst']:.5g} |")
    write(cpu,summary,cost,fields,alerts)


def write(cpu,summary,cost,fields,alerts):
    lines = [
        '# Normal motion on smooth asymmetric boundaries','',
        'The [independent references](STAR_REFERENCE.md) use no solver mesh or',
        'surface currents. Test every requested channel against degree 20. The',
        'script separately reproduces the degree 16 comparisons in each timing',
        'record. These experiments never change the public solver result.',
        '',
        '## Local geometry','',
        'Take an icosahedron, split each triangle into four and project each',
        'vertex onto a sphere. After three or four levels (suffix), place each',
        'vertex at its analytic surface radius. Run the production remesher',
        'on this piecewise flat surface. The small meshes deliberately make',
        'sensitivity to shape and field resolution visible.',
        '',
        '* Field keeps the original complex amplitude.',
        '* Facet applies the normal displacement from the solver quadrature',
        '  site to its nearest input facet. Use [the jump](RADIUS.md) without',
        '  the curvature term.',
        '* Rawfit fits a quadratic patch on the hit face and its incident faces,',
        '  using their distinct vertices once each. A distance search across a',
        '  gap would use unrelated points. Use a frame along the face and scale',
        '  lengths by the maximum distance from its centroid. Weight by',
        '  1/√(0.06 + u² + v²) in the tangent plane and solve by SVD.',
        '  Estimate the displacement to the tangent plane of this local graph',
        '  and project it onto the solver normal.',
        '* Patch also adds the trace-free curvature term of the impedance',
        '  derivative. For height g in a tangent frame use the negative Hessian',
        '  of g divided by √(1 + |∇g|²), projected on both sides into the',
        '  fitted tangent plane, with the outward sign. PEC and transmission',
        '  bodies give the same result as rawfit.',
        '* Analytic uses displacement to the known surface along the radius,',
        '  projected on the solver normal. Keep the estimated curvature. This',
        '  is a control for the fit. It still has all errors in the solved currents.',
        '',
        '## Errors by input and solver resolution','',
        'Main reaches −40 dB relative to the reference peak across all channels',
        'for each shape. Weak continues to 1e−12 of that peak. Saved and added',
        'count crossings of 3 dB versus the unmodified result. As a separate',
        'experiment, warn if the complex change exceeds (1−10^(−3/20)) times',
        'the updated amplitude. Silent counts errors over 3 dB without this',
        'specific warning. False counts warned samples already within 1 dB.',
        'No correction means this flag stays off. Complex is the maximum',
        'absolute field error divided by peak across **both** bands and all',
        'channels, including numerical zeros.',
        '',
        '| Grid | Band | Method | Samples | ≤1 dB % | >3 | Saved | Added | Silent | False | Worst dB | Complex |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*summary,'',
        '## Warnings on the unmodified field','',
        'Existing reconstructs the public geometry flag directly from the angular',
        'fields and checks its count against the solver. Facet and patch flag',
        'when their respective complex change exceeds (1−10^(−3/20)) times the',
        'original amplitude. Either uses existing or patch. Good means within',
        '1 dB. False means flagged and good. Silent means over 3 dB without this',
        'flag. Quiet is the largest absolute error without a local flag. The',
        'solver can also issue global alerts and supports two-grid checks.',
        '',
        '| Grid | Band | Rule | Total | Good | >3 | Flagged | False | Silent | Quiet dB |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|---:|',*alerts,'',
        '## Cost and signed heights','',
        f'Linux x64 on {cpu}. One low-priority worker per solve on a shared',
        'four-core quota. Wall and CPU seconds cover remeshing, the linear',
        'solve and all correction experiments including field export. Peak is',
        'process RSS. Extra is elapsed time within the callback. Cos is the',
        'smallest normal alignment with the patch. The last two columns give',
        'the maximum difference in signed height from the analytic motion.',
        '',
        '| Run | GHz | Unknowns | Wall s | CPU s | MiB | Extra s | Cos | Facet μm | Fit μm |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*cost,'',
        '## All runs','',
        'Leak measures maximum absolute field in meters below the numerical',
        'zero threshold. [Every sample over 1 dB for any method](star_misses.csv)',
        'includes all signed changes relative to the analytic boundary problem.',
        '',
        '| Case | Estimate | Main | ≤1 dB % | >3 | Worst dB | Weak | >3 | Worst dB | Complex | Leak m |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*fields,'',
        '## Reproduce','',
        'See '+', '.join(f'[{m}](star_{m}.jsonl)' for m in MISSIONS)+' and',
        '[complex fields and changes](star_motion.npz). See the [standard',
        'preflights](star_standard4plan.jsonl). Use `python -m checks.star_report`',
        'for offline scoring. For new timings first generate the two sets of',
        'series controls. Then run from tools/FULL_WAVE',
        '',
        '~~~bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'python -m unittest checks.test_star_fit',
        '(',
        '  for name in '+' '.join(CASES)+'; do',
        '    nice -n 19 python -m checks.star_motion "$name" standard --depth 4 --plan || exit',
        '  done',
        ') >results/star_standard4plan.jsonl',
        'for depth in 4 3; do',
        '  for level in tiny mid standard; do',
        '    if [ "$depth" = 3 ] && [ "$level" = standard ]; then continue; fi',
        '    (',
        '      for name in '+' '.join(CASES)+'; do',
        '        nice -n 19 python -m checks.star_motion "$name" "$level" --depth "$depth" || exit',
        '      done',
        '    ) >"results/star_${level}${depth}.jsonl" || exit',
        '  done',
        'done',
        'python -m checks.star_report --collect',
        '~~~','',
    ]
    (ROOT/'STAR_MOTION.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    run(**vars(p.parse_args()))
