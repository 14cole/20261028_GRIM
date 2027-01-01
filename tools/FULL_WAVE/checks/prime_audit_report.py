"""What fraction of real angular misses did the two-discretization check identify?"""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from fullwave.review import read as read_grid
from .austin import tables,compare
from .austin_download import REV
from .prime_audit import audit,flags,PAGING
from .prime_report import reload
from .rocket_report import read


ROOT = Path('results')
PLANS = ROOT/'prime_auditplan.jsonl'
RUNS = ROOT/'prime_audit.jsonl'
PAGE_PLAN = ROOT/'prime_pageplan.jsonl'
PAGE_RUN = ROOT/'prime_page.jsonl'
FIELDS = ROOT/'verified_aircraft.csv'
MISSES = ROOT/'verified_exceptions.csv'


def key(r):
    end = '-paged' if r['options'].get('pack_scratch') else ''
    return f"{r['name']}-{r['mesh']}-{r['ghz']:g}{end}"


def store(solved):
    with FIELDS.open('w',newline='',encoding='ascii') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow(['run','az_deg']+[f'{g}_{p}_{q}_m' for g in ('fine','coarse')
                       for p in ('VV','HH','VH','HV') for q in ('real','imag')])
        for r in solved:
            data = read_grid(r['save'],refined=True)
            a,e,f,p = data.axes
            np.testing.assert_array_equal(a,np.arange(361)*.5)
            np.testing.assert_array_equal(e,[0.])
            np.testing.assert_array_equal(f,[r['ghz']])
            np.testing.assert_array_equal(p,['VV','HH','VH','HV'])
            x,y = data.field,data.field-data.delta
            for angle,values in zip(a,np.column_stack([x[:,0,0],y[:,0,0]])):
                w.writerow([key(r),angle,*np.ascontiguousarray(values).view(float)])


def load(label):
    with FIELDS.open(encoding='ascii') as f:
        a = np.array([r[1:] for r in csv.reader(f) if r[0]==label],float)
    np.testing.assert_array_equal(a[:,0],np.arange(361)*.5)
    assert a.shape==(361,17) and np.isfinite(a).all()
    x = np.ascontiguousarray(a[:,1:]).view(complex)
    return x[:,:4],x[:,4:]


def verify(r):
    fine,coarse = load(key(r))
    az,refs = tables(r['name'],r['band'])[r['ghz']]
    for name,x in [('fine',fine),('coarse',coarse)]:
        for source,target in refs.items():
            score = compare(x[:,:2],az,target)
            previous = r['scores'][name][source]
            for k in ('over_3dB','pct_1dB','worst_dB','weak_worst_dB','weak_over_3dB'):
                np.testing.assert_allclose(score[k],previous[k],rtol=1.e-10,atol=1.e-10)
    result = audit(fine,coarse,refs['ref'])
    for name in ['fine','coarse','weak_fine','weak_coarse']:
        for k,v in result[name].items():
            np.testing.assert_allclose(v,r['check'][name][k],rtol=1.e-11,atol=1.e-11)


def write(collect,check,paged=False):
    plans,runs = read(PLANS),read(RUNS)
    assert len(plans)==len(runs)==12 and [key(r) for r in plans]==[key(r) for r in runs]
    assert all(r['revision']==REV and r['options']=={'verify':True} for r in plans+runs)
    if paged:
        p, = read(PAGE_PLAN)
        r, = read(PAGE_RUN)
        assert p['options']==r['options']==dict(verify=True,**PAGING)
        assert p['revision']==r['revision']==REV
        assert key(p)==key(r)=='IVB-AA-10.25-paged'
        idx, = [i for i,a in enumerate(runs) if key(a)==key(r).removesuffix('-paged')]
        assert [d['dof'] for d in plans[idx]['details']]==[d['dof'] for d in p['details']]
        plans.append(p)
        runs.append(r)
    cpu, = {r['cpu'] for r in plans+runs}
    assert all(r['threads']==4 and r['system']=='linux' for r in plans+runs)
    solved = [r for r in runs if r['case']=='verified_grid']
    if collect:
        store(solved)
    lines = ['# How often did the verification warning identify a bad look?','',
        'Apply the public `verify=true` option unchanged to the higher-frequency '
        '[Austin PRIME holdouts](PRIME.md). Use the same orientation, sizes, '
        'published frequencies and material properties as that report. The '
        'reference computation supplies VV and HH magnitudes on 361 azimuths '
        'at half-degree spacing. It has its own errors. The available laboratory '
        'measurements give separate comparisons below. Neither is used to '
        'construct the runtime warnings. [University license](../checks/AUSTIN_LICENSE.txt).','',
        f'Linux x64, {cpu}, four native and BLAS workers on a four-core quota. '
        'Run each case in a fresh process. The host also ran short file, build '
        'and low priority solver checks. Elapsed seconds start after reading '
        'the control tables and cover aircraft input, meshing, both solves and '
        'runtime checks. MiB is process peak RSS including the subsequent `.grim` '
        'round trip, comparison and scoring. Plan seconds sum the two estimates. '
        'Plan GB is the larger decimal memory estimate. Refusal times include '
        'all work up to that point.','',
        '| Case, GHz | Coarse | Fine | Plan s | Plan GB | s | MiB | Residual | Repeats ΔF / peak | Alerts |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|:---|']
    if paged:
        lines[-2:-2] = ['The separate **paged** row repeats the resin job with reciprocal '
            'factors and packed temporary files to fit the available memory. '
            'It keeps both meshes. Count it in the aggregates only if the original '
            'job was refused. Its preliminary plan overlapped a longer solve.','']
    replay, = read(ROOT/'before_assembly.jsonl')
    old, = [r for r in runs if key(r)==key(replay)]
    assert old['case']=='refused' and replay['case']=='pair preflight'
    assert replay['cpu']==cpu and replay['threads']==4 and replay['system']=='linux'
    assert replay['revision']==REV and replay['solves']==0
    assert old['reason']==replay['reason']
    assert (old['seconds'],old['peak_MiB'])==(replay['previous_seconds'],replay['previous_MiB'])
    saved = (f"The first {key(old)} refusal cost {old['seconds']:.3f} s and "
             f"{old['peak_MiB']:.1f} MiB. After preflighting **both** grids the "
             f"[repeat](before_assembly.jsonl) with the same {replay['options']['memory_gb']:.2f} GB "
             f"budget took {replay['seconds']:.3f} s and {replay['peak_MiB']:.1f} MiB. A guard "
             "checked that neither current solve started. Both stopped for the same reason "
             "before a field was available. There is no accuracy comparison for the refusals.")
    refused = []
    for p,r in zip(plans,runs):
        a = p.get('details',[])
        seconds = sum(d['estimated_seconds'] for d in a)
        ram = max((d['estimated_bytes']/1.e9 for d in a),default=0.)
        if r['case']=='refused':
            refused.append(f"* {key(r)} — {r['reason']}")
            lines.append(f"| {key(r)} | – | – | {seconds:.2f} | {ram:.3f} | {r['seconds']:.2f} | "
                         f"{r['peak_MiB']:.1f} | – | – | Refused |")
            continue
        if check:
            verify(r)
        fine,coarse = load(key(r))
        d = r['details']
        assert [x['dof'] for x in a]==[d['coarser']['dof'],d['dof']]
        delta = '–'
        if r['mesh']=='AA':
            prior = reload(f"{r['name']}-AA-band-{r['ghz']:g}")
            delta = f"{abs(coarse-prior).max()/abs(prior).max():.4g}"
        lines.append(f"| {key(r)} | {a[0]['dof']:,} | {a[1]['dof']:,} | {seconds:.1f} | {ram:.3f} | "
                     f"{r['elapsed']:.2f} | {r['peak_MiB']:.1f} | {d['relative_residual']:.4g} | "
                     f"{delta} | {len(d['alerts'])} |")
    lines += ['','Repeats compares all four coarser fields to the original AA defaults on '
              'the same angles. The verification run disables angular interpolation. '
              'The residual and number of distinct alerts are from the returned fine '
              'result, including refinement alerts. The [raw records](prime_audit.jsonl) '
              'retain coarse diagnostics and every alert.','',*refused,'',saved,
              *(['','[Paged plan](prime_pageplan.jsonl) and [paged run](prime_page.jsonl).'] if paged else []),'',
        '## Coverage against the reference computation','',
        'A bad look differs by more than 3 dB from the published computation. '
        'Define the scoring floor from that computation, 40 dB below its peak. '
        'The solver sees only its own fields. It uses the larger of the two '
        'computed magnitudes and the finer grid’s peak to classify a sample. '
        'Through its own floor flag a magnitude change over 1 dB. Below the '
        'floor use 3 dB and exclude values more than 80 dB below peak. A '
        'complex change divided by the larger amplitude can also flag a sample '
        'at the corresponding amplitude tolerance even if the magnitudes agree. '
        'This is the per-sample test, independent of run-wide warnings.','',
        'Count how many **bad** looks the magnitude test found and how many '
        'either test found. Flags includes all co-polar samples marked, even '
        'those in tolerance. Quiet dB is the largest error left unmarked in '
        'the indicated band. A dash means no samples. [Every bad look and the '
        'local flag](verified_exceptions.csv) and [both returned fields](verified_aircraft.csv) '
        'allow a separate audit. The weak columns refer to reference magnitudes '
        'below the scoring floor.','',
        '| Run | Grid | Through | ≤1 dB | Worst dB | Flags | Bad | Magnitude | Either | Quiet dB | Weak | Weak worst | Bad weak | Either | Quiet weak |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with MISSES.open('w',newline='',encoding='ascii') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow(['run','grid','source','azimuth','channel','difference_dB','weak',
                    'magnitude_flag','either_flag','refinement_dB','local_complex_fraction'])
        for r in solved:
            fine,coarse = load(key(r))
            mag,flag,change = flags(fine,coarse)
            for grid in ('coarse','fine'):
                band,weak = [r['check'][prefix+grid] for prefix in ('','weak_')]
                score = r['scores'][grid]['ref']
                def quiet(item):
                    return f"{item['worst_quiet']:.4f}" if item['count']>item['flags'] else '–'
                lines.append(f"| {key(r)} | {grid} | {band['count']} | {score['pct_1dB']:.2f}% | "
                    f"{score['worst_dB']:.4f} | {band['flags']} | {band['off']} | {band['magnitude']} | "
                    f"{band['detected']} | {quiet(band)} | {weak['count']} | {score['weak_worst_dB']:.4f} | "
                    f"{weak['off']} | {weak['detected']} | {quiet(weak)} |")
                for source,item in r['scores'][grid].items():
                    counted = [0,0]
                    for az,channel,err,below in item['over_3dB_samples']:
                        i,j = int(round(2*az)),int(channel=='HH')
                        w.writerow([key(r),grid,source,az,channel,err,int(below),int(mag[i,j]),int(flag[i,j]),
                                    change.db[i,j],change.relative[i,j]])
                        counted[int(below)] += int(flag[i,j])
                    if source=='ref':
                        assert counted==[band['detected'],weak['detected']]
    lines += ['','### Aggregate without counting both CAD meshes together','',
              '| Input | Grid | Range | Samples | Within 1 dB | Flags | Bad | Found | Missed | Worst quiet dB |',
              '|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    unique = {}
    for row in solved:
        unique.setdefault((row['name'],row['mesh'],row['ghz']),row)
    for mesh in ('AA','AB'):
        for name in ('coarse','fine'):
            for prefix,desc in (('','Through'),('weak_','Weak')):
                group = [r['check'][prefix+name] for r in unique.values() if r['mesh']==mesh]
                def total(k):
                    return sum(x[k] for x in group)
                n = total('count')
                if n:
                    lines.append(f"| {mesh} | {name} | {desc} | {n} | {100*total('within_one')/n:.2f}% | "
                                 f"{total('flags')} | {total('off')} | {total('detected')} | "
                                 f"{total('off')-total('detected')} | {max(x['worst_quiet'] for x in group):.4f} |")
    lines += ['','## Against measured magnitudes','',
              'Use the authors’ equivalent s1 frequency and sample tables for each available '
              'physical model. Each measurement has its own floor.','',
              '| Run | Grid | Source | Through | ≤1 dB | Bad | Worst dB | Weak | Bad weak | Weak worst dB |',
              '|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in solved:
        for name in ('coarse','fine'):
            for source,s in sorted(r['scores'][name].items()):
                if source!='ref':
                    lines.append(f"| {key(r)} | {name} | {source} | {s['above_floor']} | "
                                 f"{s['pct_1dB']:.2f}% | {s['over_3dB']} | {s['worst_dB']:.4f} | "
                                 f"{s['looks']-s['above_floor']} | {s['weak_over_3dB']} | {s['weak_worst_dB']:.4f} |")
    lines += ['','## Repeat in tools/FULL_WAVE','',
              'Fetch the same archives as [PRIME](PRIME.md). Run the final command '
              'without either switch to rebuild the report from the committed files. '
              'To repeat the historical refusal use code at `13ee4ac` for the initial '
              '12 pairs and the same memory limit. The solver now checks the two '
              'plans together. Run `before_assembly` on current code with the archived '
              'initial refusal. Its test assumes that particular memory ceiling.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for path,which in [(PLANS,' --plan'),(RUNS,'')]:
        lines += ['(']+[f"  python -m checks.prime_audit {r['name']} {r['band']} --mesh {r['mesh']}{which} || exit"
                        for r in runs if not r['options'].get('pack_scratch')]+[') >'+str(path)]
    lines += ['python -m checks.before_assembly >results/before_assembly.jsonl']
    if paged:
        command = 'python -m checks.prime_audit IVB 3 --mesh AA --paged'
        lines += [command+' --plan >'+str(PAGE_PLAN),command+' >'+str(PAGE_RUN)]
    extra = ' --paged' if paged else ''
    lines += ['python -m checks.prime_audit_report --collect --check'+extra,'~~~','']
    (ROOT/'PRIME_AUDIT.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    p.add_argument('--check',action='store_true')
    p.add_argument('--paged',action='store_true',default=PAGE_RUN.exists())
    write(**vars(p.parse_args()))
