"""Score complete results in results/ or a freshly timed local test set."""
from __future__ import annotations

from collections import defaultdict
import sys

from .vehicle_archive import (OUT,WORK,SETS,RUNS,files,load,metadata,read_controls,
                              write,local,require)
from .vehicles import COMMIT,SUBTREE,CONTROLS,REFERENCED
from .vehicle_sizes import CUTS,LAYERS
from .vehicle_score import HEAD,score,combine,audit_score,write_csv,check_rule

REPO = 'https://github.com/14cole/20261028_GRIM'
TITLES = {
    'linux':'Linux repeat of complete cases',
    'review':'Windows, original drawings',
    'fine':'Windows, original drawings at finer resolution',
    'pairs':'One missing fin at three frequencies',
    'layer':'Explicit dielectric layer at 3 GHz',
    'local':'Local reproduction',
}
TABLE = [
    '| Test | Control | ≥−40 | ≤1 dB % | >3 dB | Worst dB | Below −40 | Crossed −40 | Total misses | Complex |',
    '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|',
]
TIME = [
    '| Test | Host | Currents | Sectors | Wall s | CPU s | Peak MiB | Scratch GB | Residual | Inside | Alerts |',
    '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
]


def metrics(row):
    d = row['details']
    return dict(dof=d['dof'],sectors=d['sectors'],wall_s=row['seconds'],cpu_s=row['process_s'],
                MiB=row['peak_MiB'],disk_GB=d['hierarchy']['scratch_io']['peak_bytes']/1.e9,
                residual=d['relative_residual'],interior=d.get('interior',{}).get('max_field'),
                alerts=len(d['alerts']))


def time_line(row,host):
    m = metrics(row)
    inside = '–' if m['interior'] is None else f"{m['interior']:.4g}"
    return (f"| {row['tag']} | {host} | {m['dof']:,} | {m['sectors']} | {m['wall_s']:.2f} | "
            f"{m['cpu_s']:.2f} | {m['MiB']:.1f} | {m['disk_GB']:.3f} | {m['residual']:.4g} | "
            f"{inside} | {m['alerts']} |")


def line(test,control,s):
    near = f"{100*s['close']/s['strong']:.3f}" if s['strong'] else '–'
    return (f"| {test} | {control} | {s['strong']:,} | {near} | {s['strong_errors']} | "
            f"{s['worst_dB']:.5g} | {s['weak']:,} | {s['weak_errors']} | {s['errors']} | "
            f"{s['complex_peak']:.5g} |")


def review_lines(group,rows,data,ref,misses,scores):
    out = []
    limits = defaultdict(list)
    for name,f in data.items():
        if name not in REFERENCED:
            continue
        key = name.removeprefix('fine-')
        y = ref[key]
        x = f[:,:2]
        q = score(x,y)
        audit_score(x,y,q)
        misses.extend(q.rows(group+'/'+name,'finer control',key))
        s = q.stats()
        scores.append(dict(group=group,test=name,control=key,channels='VV HH',**s))
        out.append(line(name,f"{rows[name]['reference_dof']:,} currents",s))
        limits['PEC' if CONTROLS[key][1]=='pec' else 'Coated'].append(s)
    if group in ('review','fine') and len(out)==len(CONTROLS):
        all_cases = []
        for label,expected in [('PEC',11539),('Coated',5790)]:
            summary = combine(limits[label])
            require(summary['strong']==expected,'Check the absolute floor and channel order')
            all_cases.append(summary)
            out.append(line('All '+label,'supplied',summary))
        out.append(line('All cases','supplied',combine(all_cases)))
    return out


def paired_lines(group,rows,data,misses,scores):
    out = []
    for name,f in data.items():
        if name not in CUTS and name not in LAYERS:
            continue
        if not name.endswith('-A'):
            continue
        key = name[:-1]+'B'
        if key not in data:
            continue
        a,b = rows[name],rows[key]
        require(a['geometry']==b['geometry'] and a['inputs']==b['inputs'],'Changed paired target')
        require(a['details']['dof']<b['details']['dof'],'Finer mesh has no more currents')
        require(a['details']['sectors']==b['details']['sectors'],'Changed symmetry')
        for n,which in [(4,'all'),(2,'VV HH')]:
            x,y = f[:,:n],data[key][:,:n]
            q = score(x,y)
            audit_score(x,y,q)
            if n==4:
                misses.extend(q.rows(group+'/'+name,'grid B',key))
            s = q.stats()
            scores.append(dict(group=group,test=name,control=key,channels=which,**s))
            out.append(line(name+' '+which,key,s))
    return out


def report_group(group,rows,data,ref,hosts,alerts,misses,scores):
    text = ['## '+TITLES[group],'']
    if group in RUNS:
        run,version = RUNS[group]
        text += [f'[Actions run {run}]({REPO}/actions/runs/{run}) at `{version}`.',
                 'Every entry has its own process. Different jobs can have different host CPUs.','']
    log,fields = files(group)
    text += [f'[Records]({log.name}) and [all complex fields]({fields.name}).','',*TIME]
    refusals = []
    for name,r in rows.items():
        if r['case']=='refused':
            refusals.append(f"* {name} stopped after {r['seconds']:.2f} s, "
                            f"{r['peak_MiB']:.1f} MiB on {r['cpu']}. {r['reason']}")
            continue
        h = (r['system'],r['cpu'],r['threads'],r['python'],r['numpy'],r['scipy'])
        key = hosts.setdefault(h,'H'+str(len(hosts)+1))
        text.append(time_line(r,key))
        for alert in r['details']['alerts']:
            alerts.append((group,name,alert))
    text += ['']
    if refusals:
        text += refusals+['']
    actual = review_lines(group,rows,data,ref,misses,scores)
    pairs = paired_lines(group,rows,data,misses,scores)
    if actual:
        text += ['### Against supplied controls','',*TABLE,*actual,'']
    if pairs:
        text += ['### Mesh differences','',
                 'B is the finer comparison mesh. No truth field is available. '
                 'The two-channel row is a subset of the four-channel row. The CSV counts each sample once.',
                 '',*TABLE,*pairs,'']
    if any(t in LAYERS for t in data):
        text += ['The coating depth is nominal. At a sharp corner the beveled mesh cannot keep '
                 'an exact 2 mm normal offset everywhere. The solver recorded the following '
                 'geometry checks on the remeshed supports.','']
        for t in LAYERS:
            if t in data:
                notes = [a for a in rows[t]['details']['notes'] if a.startswith('Beveled ')]
                if notes:
                    text.append(f'* {t} — {notes[-1]}.')
        text.append('')
    return text


def comparisons(groups,misses):
    text = []
    for g,(rows,data) in groups.items():
        if g=='linux' or 'linux' not in groups:
            continue
        baseline,other = groups['linux']
        for key in sorted(set(data)&set(other)):
            x,y = other[key],data[key]
            r = rows[key]
            different = baseline[key]['details']['dof']!=r['details']['dof']
            result = score(x,y)
            audit_score(x,y,result)
            misses.extend(result.rows('linux/'+key,'platform',g+'/'+key))
            q = result.stats()
            text.append(line(key+(' (different mesh)' if different else ''),g,q))
    return text


def report(groups,root):
    check_rule()
    ref = read_controls()
    m = metadata()['geometry']
    hosts,misses,scores,alerts = {},[],[],[]
    parts = []
    for name,(rows,fields) in groups.items():
        parts += report_group(name,rows,fields,ref,hosts,alerts,misses,scores)
    platform = comparisons(groups,misses)
    strong_misses = sum(q['strong_errors'] for q in scores if q['channels']=='all' or q['test'] in REFERENCED)
    weak_misses = sum(q['weak_errors'] for q in scores if q['channels']=='all' or q['test'] in REFERENCED)
    primary = [r for r in misses if r[1]!='platform']
    require(len(primary)==strong_misses+weak_misses,'Miss counts disagree')
    require(len(set((r[0],r[1],r[3],r[7]) for r in misses))==len(misses),'Duplicate miss')
    write_csv(root/'vehicle_misses.csv',HEAD,misses)
    write_csv(root/'vehicle_alerts.csv',['group','test','message'],alerts)
    if scores:
        write_csv(root/'vehicle_scores.csv',list(scores[0]),[list(r.values()) for r in scores])
    lines = [
        '# Four original drawings, one missing fin and one physical layer','',
        f'[Review input tree]({REPO}/tree/{COMMIT}/{SUBTREE}) at `{COMMIT}`. '
        '[Input digests and axes](vehicle_inputs.json). [Supplied F arrays](vehicle_controls.npz). '
        'Each grid contains all 724 monostatic directions. Use VV and HH for the comparisons '
        'with archived fields. Preserve both complex cross channels for the mesh comparisons.',
        '',
        '**Absolute threshold.** Compute σ = 4π|F|² in m². If the comparison value is at '
        'least −40 dBsm, count a miss for an absolute difference greater than 3 dB. Otherwise '
        'count a miss if the test reaches or exceeds −40 dBsm. A crossing from below counts '
        'even for a difference smaller than 3 dB. A weak look can get arbitrarily weaker. '
        'Worst dB and the percentage within 1 dB cover the first group only. Complex is '
        'max |F − F₀| divided by max |F₀|, across all listed channels in one run. Combined '
        'rows take the worst of these fractions and pool the sample counts.',
        '',
        '[Every miss](vehicle_misses.csv) gives the zero-based sample row, nose angle, tab '
        'azimuth, elevation, channel, control and computed levels, signed error, reason and '
        'complex difference magnitude in meters. [Machine-readable scores](vehicle_scores.csv) '
        'and [all run warnings](vehicle_alerts.csv) accompany it. Group prefixes keep repeats '
        'separate. No run uses a mixture of samples from competing grids.',
        '',
        'The arrays have rows in increasing elevation 0°, 10°, 20°, 30°. Within each cut the '
        'azimuth decreases from 90° to −90°, or 0° to 180° from the nose. The input coordinates '
        'are rotated from (x,y,z) to (y,z,x) to match the tab. The public GRIM archive uses '
        'ascending azimuth. Both vertical signs cancel in VV. Surface impedance is 1.4 + 65j Ω. '
        'For body-only cases, faces with a vertex beyond the polygonal barrel by more than '
        '0.1 mm are bare. The reference solutions are the review’s high-resolution numerical '
        'controls. Some of the new meshes have more currents than these controls. Geometry and '
        'discretization uncertainty remain on both sides of the comparison.',
        '',
        'Use the four CAD files unchanged in these comparisons. The initial grid requests '
        '0.115 wavelengths at 1.5 GHz and 0.154 at 3 GHz with edge grading 0.50. The second '
        'uses fine quadrature, 0.085 and 0.115 wavelengths, grading 0.425. Both refine fins '
        'and tips. The bare combined equation has magnetic weight 0.01. The impedance equation '
        'uses separate electric and magnetic currents. See `checks/vehicles.py`.',
        '',
        '### Geometry and paired grid definitions','',
        'For `seven` remove the +x aft fin on the 84 in canards drawing in its original frame. '
        'Repair the opening on the two original polygon flats, then retain the +y half and its '
        'mirror to remove small triangulation asymmetries. '
        f'The intact mirrored skin differs by up to {m["mirror_gap_m"]*1.e3:.6g} mm in two-way '
        'sampling at CAD vertices, edge midpoints and centroids. '
        f'The modified skin has {m["new_faces"]:,} faces and one detected mirror, y = 0. '
        f'The closed volume fell by {m["missing_volume_m3"]*1.e6:.5g} cm³. PEC and full impedance '
        'coverage use the same underlying geometry. The constitutive law can change the automatic mesh.',
        '',
        'For `layer` use the repository’s 100 in scaled finned rocket (`rocket.stl`) with '
        'a conformal 2 mm dielectric on PEC, relative ε = 2.72 − 0.08j and μ = 1. Resolve '
        'both surfaces by transmission equations. At sharp edges cap miters beyond three '
        'thicknesses. These are physical changes at the edges. '
        'For both sets, A requests 0.240 wavelengths and B 0.208 using survey quadrature. '
        'The layer target accounts for its shorter wavelength. A is coarser than survey. '
        'Agreement between the two meshes cannot establish the error against truth. '
        'See `checks/vehicle_sizes.py`.',
        '',
        '### Resources and checks','',
        'Use four native workers and four BLAS threads, one process per measurement. '
        'Linux has a four-core quota and a 16 GiB memory ceiling, shared with short development '
        'checks. Windows uses hosted x64 runners. Wall and process CPU seconds include preparation '
        'by the solver, meshing, assembly, solution and field evaluation. They exclude fixture '
        'preparation, GRIM export and reload. Peak MiB is the process high-water mark through '
        'the solve, RSS on Linux and working set on Windows. Scratch GB is the maximum logical '
        'temporary file extent in decimal GB. It excludes grid files and includes reused extents '
        'only once. See each `scratch_io` record for cumulative reads and writes. Residual is a '
        'projected check on the solved equations. Inside is maximum sampled interior electric '
        'field relative to incidence, where available. Neither is a bound on RCS error.',
        '',
        '| Host | OS | CPU | Threads | Python | NumPy | SciPy |',
        '|---|---|---|---:|---|---|---|',
    ]
    for host,key in hosts.items():
        lines.append('| '+' | '.join(map(str,(key,*host)))+' |')
    lines += ['',*parts]
    if platform:
        lines += ['## Same input on both platforms','',
                  'Linux against Windows, all channels. Mesh counts can agree even if coordinates '
                  'or current ordering differ. This tests repeatability, independent of truth.',
                  '',*TABLE,*platform,'']
    lines += [
        '## Repeat','',
        'Run from `tools/FULL_WAVE` in the repository. Recreate the retained report with '
        '`python -m checks.vehicle_report` offline. To reproduce new measurements on either '
        'system use the commands below. The first command needs Git access to the public repository.',
        '',
        '~~~sh',
        'python -m checks.vehicles fetch',
        'python -m checks.vehicle_runs review',
        'python -m checks.vehicle_runs fine',
        'python -m checks.vehicle_runs seven-pec-3-A seven-pec-3-B seven-all-3-A seven-all-3-B',
        'python -m checks.vehicle_runs seven-pec-6-A seven-pec-6-B seven-all-6-A seven-all-6-B',
        'python -m checks.vehicle_runs seven-pec-10-A seven-pec-10-B seven-all-10-A seven-all-10-B',
        'python -m checks.vehicle_runs layer-3-A layer-3-B',
        'python -m checks.vehicle_report local',
        '~~~','',
        'A single tag also works, for example `python -m checks.vehicles seven-all-10-B plan` '
        'for the estimate and `python -m checks.vehicle_runs seven-all-10-B` for the actual solve. '
        'The driver tests the GRIM archive after timing and prints compressed fields for CI. '
        'Local grids and the fresh score files are in `scratch/vehicles`. '
        'The full-scale timings can take hours. Use a local drive with free space for the '
        'forecast or accept a possible cap refusal. A preflight estimate is never counted as a solve.',
        '',
        'To import CI measurements, save each timing-step log including all `FW_VEH` lines as '
        '`scratch/vehicles/winJOB.packet`. See the run and job identifiers in the JSONL records. '
        'Generate the corresponding archives with these commands.',
        '',
        '~~~sh',
    ]
    first = len(lines)
    for group,(rows,_) in groups.items():
        if group in RUNS:
            jobs = sorted({r['job'] for r in rows.values()})
            lines.append(f"python -m checks.vehicle_archive {group} "+' '.join(map(str,jobs)))
    if len(lines)==first:
        del lines[first-3:]
    else:
        lines += ['~~~','']
    body = '\n'.join(lines)
    if root==WORK:
        for name in ('vehicle_inputs.json','vehicle_controls.npz'):
            body = body.replace(f'({name})',f'(../../results/{name})')
    (root/'VEHICLES.md').write_text(body,encoding='utf8')
    print(len(primary),'misses including mesh comparisons and repeated cases,',
          len(misses)-len(primary),'additional platform crossings or misses')


def main():
    if sys.argv[1:]==['local']:
        keys = [tag for tag in (*REFERENCED,*CUTS,*LAYERS) if (WORK/(tag+'.json')).is_file()]
        require(keys,'Run checks.vehicle_runs first')
        write('local',(local(k) for k in keys),WORK)
        report(dict(local=load('local',WORK)),WORK)
    elif not sys.argv[1:]:
        report({k:load(k) for k in SETS if files(k)[0].exists()},OUT)
    else:
        raise SystemExit('Use python -m checks.vehicle_report [local]')


if __name__=='__main__':
    main()
