"""Exterior stress and material jumps versus independent RCS and grid checks."""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np

from .rocket_report import read
from .repeated import package,field
from .traction_challenge import LIST,problem
from .traction_cases import LEVELS
from .volume_series_report import error


ROOT = Path('results')
MODES = ['normal','air','jump','air_length','jump_length']
LEVEL = ['tiny','mid']
VECTOR = {'air_length':'vector','jump_length':'all jump'}


def measures(records,tag,kind,u,a,y,az,el,sink,complex_control=True):
    n = y.shape[1]
    z = a['field'][:,:n]
    assert y.shape==z.shape and np.isfinite(y).all()
    assert all(np.isfinite(x).all() for x in a.values())
    assert y.size==len(az)*n
    s = error(z[:,None,:],y[:,None,:])
    band,weak,delta = (s[k][:,0] for k in ['main','weak','db'])
    values = [a[m][:,:n] for m in MODES]
    motion = [(abs(v) if mode in VECTOR else abs(v-z)) for mode,v in zip(MODES,values)]
    for i,j in [(1,3),(2,4)]:
        assert np.all(motion[i]<=motion[j]+1.e-8*abs(z).max())
    good,bad = abs(delta)<=1.,abs(delta)>3.
    for label,b in [('main',band),('weak',weak)]:
        for group in {kind,u}:
            for name,move in zip(MODES,motion):
                for t in (1,3):
                    test = move>(1-10**(-t/20.))*abs(z)
                    rec = records[group,label,name,t]
                    for index,mask in [('total',b),('good',good),('bad',bad),('flags',test),
                                       ('false',test&good),('miss',bad&~test)]:
                        rec[index] += int((mask&b).sum())
                    rec['quiet'] = max(rec['quiet'],float(abs(delta[b&~test]).max(initial=0.)))
    for i,j in np.argwhere(~good&(band|weak)):
        sink.writerow([tag,az[i],el[i],('VV','HH','VH','HV')[j],int(weak[i,j]),delta[i,j],
                       abs(z[i,j]),abs(y[i,j]),*[d[i,j] for d in motion]])
    ratio = [f'{q.max()/abs(z).max():.4g}' for q in motion]
    peak = f"{s['peak']:.4g}" if complex_control else '–'
    return (f"| {tag} | {band.sum()} | {s['pct']:.3f} | {s['off']} | {s['band']:.5g} | "
            f"{weak.sum()} | {s['missed']} | {s['dark']:.5g} | {peak} | "
            +' | '.join(ratio)+' |')


def archive(rows,path):
    data = {}
    for r in rows:
        if r['case']=='refused':
            continue
        label = r['label']
        with np.load(Path('scratch')/f'traction-{label}.npz') as v:
            for key in v.files:
                data[label+'_'+key] = np.asarray(v[key],complex)
    package(path,data)


def table(data,groups):
    rows = []
    for group in groups:
        for band in ('main','weak'):
            for mode in MODES:
                for t in (1,3):
                    d = data[group,band,mode,t]
                    if d['total']:
                        rows.append(f"| {group} | {band} | {VECTOR.get(mode,mode)} | {t} | "
                                    f"{d['total']:,} | {d['flags']:,} | {d['false']:,} / {d['good']:,} | "
                                    f"{d['miss']} / {d['bad']} | {d['quiet']:.5g} |")
    return ['| group | set | test | D | samples | flags | false / good | missed / bad | quiet dB |',
            '|---|---|---|---:|---:|---:|---:|---:|---:|',*rows]


def summarize(rows,collect,challenge,cpu):
    title = 'aircraft' if challenge else 'pairs'
    values = ROOT/f'traction_{title}.npz'
    misses = ROOT/f'traction_{title}_misses.csv'
    if collect:
        archive(rows,values)
    data = defaultdict(lambda:defaultdict(int))
    tests,cost,refused = [],[],[]
    with np.load(values) as storage,misses.open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','azimuth','elevation','channel','weak','error_dB','computed_m',
                    'control_m',*[x+'_delta_m' for x in MODES]])
        for r in rows:
            tag = r['label']
            if r['case']=='refused':
                refused.append(f"* {tag} refused after {r['seconds']:.1f} s with "
                               f"{r['peak_MiB']:.1f} MiB peak. {r['reason']}")
                continue
            def a(name):
                return field(storage,tag+'_'+name)
            def arrays(prefix):
                return {m:a(prefix+m) for m in ['field',*MODES]}
            d = r['details']
            if challenge:
                name = r['body']
                _,_,az,_,_,refs = problem(name,r['number'])
                np.testing.assert_array_equal(az,a('az').real)
                for level in r['grids']:
                    v = arrays(level+'_')
                    for ref,y in refs.items():
                        desc = f'{tag} {level} {ref}'
                        group = name+' '+level if ref=='published' else name+' '+ref
                        tests.append(measures(data,desc,group,group,v,y,az,np.zeros_like(az),
                                              w,ref!='published'))
                stats = r['stats']
                counts = ([d['coarser']['dof']] if 'coarser' in d else [])+[d['dof']]
            else:
                x,y,truth = a('az').real,a('el').real,a('reference')
                v = arrays('')
                tests.append(measures(data,tag,r['level'],r['kind'],v,truth,np.repeat(x,len(y)),
                                      np.tile(y,len(x)),w))
                stats = [r]
                counts = [d['dof']]
            extra = sum(z['derivative_s'] for z in stats)
            size = max(z['storage'] for z in stats)/2**20
            err = max(z['reprojection'] for z in stats)
            assert err<=1.e-8
            cost.append(f"| {tag} | {r['ghz']:g} | {'/'.join(f'{n:,}' for n in counts)} | "
                        f"{r['seconds']:.3f} | {r['cpu_s']:.3f} | {extra:.3f} | {size:.2f} | "
                        f"{r['peak_MiB']:.1f} | {err:.3g} |")
    groups = sorted({k[0] for k in data})
    if challenge:
        heading = 'Aircraft and finned bodies'
        intro = ('Each PRIME run uses both grids of the [previous audit](PRIME_AUDIT.md) '
                 'and the published co-polar amplitudes at positive nose azimuths. The '
                 'original and tight fin controls are numerical. See [the PEC grids]'
                 '(CURRENT.md) and [impedance grids](LOADED.md) for their disagreements. '
                 'The finned-body runs use a single mesh with angular interpolation '
                 'disabled. Do not tune on these aircraft.')
        workers = 4
    else:
        heading = 'Two oblique spheres'
        intro = ('Use all four channels of the multipole [gap controls](GAPS.md) with '
                 'the finer reference order. Same input icospheres, smaller meshes. '
                 'Each of the two resolutions has PEC, bulk, mixed and surface '
                 'impedance variants. Groups by boundary type combine both mesh sizes.')
        workers = 1
    return ['## '+heading,'',intro,'',
            f'Linux x64, {cpu}. Workers per process {workers}, native and BLAS. '
            'Four-core quota, shared host. One process per row. Wall and CPU '
            'seconds include the solver, reconstruction, independent radiation '
            'test and output. Derivative seconds include the tensor contractions '
            'and frame transformations. Kept is the size of the extra current '
            'array in MiB. RSS is process peak in MiB. Repeat is maximum complex '
            'field difference from an independent projection divided by peak.','',
            '| setting | GHz | currents | wall s | CPU s | derivative s | kept | RSS | repeat |',
            '|---|---:|---:|---:|---:|---:|---:|---:|---:|',*cost,'',*refused,'',
            *table(data,groups),'',
            f'[Computed arrays]({values.name}) and [per-look error above 1 dB]'
            f'({misses.name}). A scalar string in the NPZ references a byte-identical '
            'array under the named key. ΔF uses the peak-normalized complex difference '
            'where complex controls are available. The last five columns give maximum '
            'diagnostic discrepancies divided by computed peak.','',
            '| setting | main | % ≤1 | >3 | max dB | weak | >3 | max dB | ΔF | normal | air | jump | vector | all jump |',
            '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*tests,'']


def run(collect,challenge):
    groups = [(level,read(ROOT/f'traction_{level}.jsonl')) for level in LEVEL]
    rows = [a for _,g in groups for a in g]
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' and r['threads']==1 for r in rows)
    assert {r['label'] for r in rows}=={
        f'{kind}-{mm:g}-{level}' for mm in (12.,2.,.25)
        for kind in ('pec','mixed','bulk','opaque') for level in LEVEL}
    plans = read(ROOT/'traction_plans.jsonl')
    assert {r['label'] for r in plans}=={f'{k}-{n:g}' for k in LIST for n in LIST[k]}
    assert all(r['case']=='plan' for r in plans)
    lines = ['# A translation check from the two exterior currents','',
        'The [PEC displacement test](TRANSLATION.md) used one normal stress. '
        'For a dielectric or impedance body recover both exterior traces. '
        'This tests the same translation without moving any vertex.','',
        '## Derivation','',
        'Write h = η₀ H. For two incident polarizations a and b at the same '
        'monostatic direction r, use the bilinear Maxwell stress','',
        '~~~text','S(u,v) = u vᵀ + v uᵀ − (u·v) I',
        'T = ε S(Eₐ,Eᵦ) − μ S(hₐ,hᵦ)',
        'g = k₀ ∫ T_air n dS / (8πj) = r Fᵦₐ.','~~~','',
        'In a uniform source-free region div T vanishes by Maxwell’s equations. '
        'The exterior normal points toward air. On a remote sphere the outgoing '
        'pair cancels in the radial traction. The two incident and scattered '
        'cross terms give the monostatic reaction. Equivalently use the first '
        'variation under a translation and the exp(2jk₀ r·t) phase law. '
        'The minus on the magnetic term follows from the unconjugated '
        'time-harmonic products. On an air boundary, the normal components are '
        'Eₙ = j div J / k₀ and hₙ = j div M / k₀. For continuous traces,','',
        '~~~text','Eₜ = n × M,    hₜ = −n × J',
        'Dₙ = j div J / k₀,    Bₙ = j div M / k₀',
        'n·Tn = μ Jₐ·Jᵦ − ε Mₐ·Mᵦ − div Jₐ div Jᵦ/(k₀² ε) + div Mₐ div Mᵦ/(k₀² μ)',
        'Pₜ Tn = Eₜₐ Dₙᵦ + Eₜᵦ Dₙₐ − hₜₐ Bₙᵦ − hₜᵦ Bₙₐ.','~~~','',
        'On a homogeneous penetrable object one can subtract the interior '
        'traction. Its exact integral is zero, and its tangential part cancels '
        'the exterior one locally. On a PEC the expression reduces to the '
        'earlier normal integrand. On a loaded conductor use the exterior '
        'traction including its tangential component. Integrate using exact '
        'panel moments. Independent tests recompute the tensor from the '
        'six-point field values, verify the PEC reduction and check an '
        'air-to-air interface.','',
        '## Decision rule','',
        'Use |r·g−F| for the normal-only control, full exterior air traction, '
        'and the jump across each isolated homogeneous interface. The '
        'normal-only control omits a physical term. For vector and all jump '
        'use ‖g−rF‖ with the full air and jump tractions respectively. '
        'D is the original 1 or 3 dB threshold. Flag a discrepancy above '
        '(1−10^(−D/20)) times the computed channel amplitude. None of these '
        'estimates uses the reference. Main is through −40 dB relative to the '
        'joint control peak. Weak continues down to 1e−12 of peak amplitude. '
        'Good means error within 1 dB. False means flagged and good. Bad means '
        'above 3 dB. Quiet is the largest absolute error without a flag, zero '
        'if the set is empty. Exclude numerical zeros from both sets.','',
        'Separate the change in shape caused by remeshing from the residual '
        'of a stress identity on that new shape. A large physical error can '
        'remain even when both fields and their stresses are accurate on '
        'the wrong shape. Keep this diagnostic experimental.','',
        '| setting | minimum currents | external step | grade |','|---|---:|---:|---:|',
        *[f"| {level} | {LEVELS[level]['minimum']} | {LEVELS[level]['spacing']} | "
          f"{LEVELS[level]['grading']} |" for level in LEVEL],'',
        *summarize(rows,collect,False,cpu)]
    if challenge:
        tests = read(ROOT/'traction_actual.jsonl')
        assert [r['label'] for r in tests]==[r['label'] for r in plans]
        assert all(r['system']=='linux' and r['threads']==4 and r['cpu']==cpu for r in tests)
        lines += summarize(tests,collect,True,cpu)
    else:
        lines += ['## Frozen extension','',
                  'The [planned aircraft and assembly cases](traction_plans.jsonl) use '
                  'the same two thresholds. Do not recalibrate on these targets.','']
    cmd = ['## Repeat from tools/FULL_WAVE','',
           'Prepare the sphere pair controls as in [Gaps](GAPS.md). '
           'Use [the PRIME instructions](PRIME.md) for the public inputs.','',
           '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
           'for mm in 12 2 .25; do',
           '  order=48',
           '  if [ "$mm" = .25 ]; then order=96; fi',
           '  for kind in pec mixed bulk opaque; do',
           '    python -m checks.gaps "$kind" "$mm" --prepare --degree "$order" || exit',
           '  done','done',
           'for level in tiny mid; do',
           '  for mm in 12 2 .25; do',
           '    for kind in pec mixed bulk opaque; do',
           '      nice -n 19 python -m checks.traction_cases "$kind" "$mm" "$level" || exit',
           '    done','  done >"results/traction_\u0024level.jsonl"','done']
    for trial in (['plans','actual'] if challenge else ['plans']):
        if trial=='actual':
            cmd.append('export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4')
        cmd += ['(']+['  '+('nice -n 19 ' if trial=='plans' else '')+
                       f"python -m checks.traction_challenge {r['body']} {r['number']:g}"+
                       (' --plan' if trial=='plans' else '')+' || exit' for r in plans]
        cmd.append(f') >results/traction_{trial}.jsonl')
    cmd += ['python -m checks.traction_report --collect'+(' --challenge' if challenge else ''),'~~~','']
    (ROOT/'TRACTION.md').write_text('\n'.join(lines+cmd),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    p.add_argument('--challenge',action='store_true')
    run(**vars(p.parse_args()))
