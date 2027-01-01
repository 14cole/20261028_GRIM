"""Run both-control comparison with the later external sizing and CFIE share."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

from .baseline import REVISED,SHARP
from .current_report import CSV,label,short
from .equal_report import audit,pass_band
from .large_pec import load
from .matched_report import comparable,restore
from .rocket_report import read
from .rocket_suite import detail


ROOT = Path('results')


def external_label(r,title):
    return title if r['factor']==1 else f"×{r['factor']:g}"


def score(item,target):
    row,x = item
    diff = detail(x,target)
    result = dict(row,**diff,leak=float(abs(x[:,2:]).max()))
    p = abs(target[:,:2]).max()
    db = 20*np.log10(np.maximum(abs(x[:,:2]),1.e-15*p)/np.maximum(abs(target[:,:2]),1.e-15*p))
    return result,db


def rank(controls,cases,criteria):
    ordered = sorted(cases,key=lambda a:a['seconds'])
    return next((r for r in ordered if all(criteria(lookup,r['tag']) for lookup in controls)),None)


def pairs(g,controls,base,current,title):
    rules = [
        ('Band',lambda lut,k:pass_band(lut[k])),
        ('All',lambda lut,k:pass_band(lut[k]) and not lut[k]['weak_over_3dB']),
        ('3 dB only',lambda lut,k:not (lut[k]['over_3dB'] or lut[k]['weak_over_3dB'])),
        (title+' default',lambda lut,k:comparable(lut[k],lut[title]))]
    pairs = [(name,rank(controls,base,rule),rank(controls,current,rule)) for name,rule in rules]
    for ext in sorted(base,key=lambda r:r['seconds']):
        rule = lambda lut,k:comparable(lut[k],lut[ext['tag']])
        pairs.append(('Match '+ext['tag'],ext,rank(controls,current,rule)))
    for name,a,b in pairs:
        ratio = '– | –'
        if a and b:
            ratio = f"{a['seconds']/b['seconds']:.2f}× | {a['peak_MiB']/b['peak_MiB']:.2f}×"
        yield f"| {g:g} | {name} | {short(a)} | {short(b)} | {ratio} |"


def tables(core,original,settings,fields,archive,title):
    summary,paired,cross = [],[],[]
    for g in sorted({r['ghz'] for r in core}):
        old, = [r for r in original if r['ghz']==g]
        ours = [r for r in core if r['ghz']==g and r['tag']!='tight']
        inputs = [(r,load(label(r),CSV)) for r in ours]
        external = [dict(r,tag=external_label(r,title)) for r in settings if r['ghz']==g and r['case']=='baseline']
        assert any(r['tag']==title for r in external)
        external_data = [(r,fields[g,r['factor']]) for r in external]
        all_items = [(dict(old,tag='First'),archive[g,'baseline'])]+external_data+inputs
        targets = [('original',archive[g,'reference']),('tight',load(f'tight-{g:g}',CSV))]
        lookups = []
        for ref,y in targets:
            lut,errors = {},{}
            for entry in all_items:
                row,db = score(entry,y)
                tag = row['tag']
                assert tag not in lut
                lut[tag],errors[tag] = row,db
                d = row.get('details',row)
                summary.append(f"| {g:g} | {ref} | {tag} | {d['dof']:,} | {row['seconds']:.2f} | "
                    f"{row['peak_MiB']:.1f} | {row['above_floor']} | {row['pct_1dB']:.2f}% | "
                    f"{row['over_3dB']} | {row['worst_dB']:.4f} | {row['looks']-row['above_floor']} | "
                    f"{row['weak_over_3dB']} | {row['weak_worst_dB']:.4f} | "
                    f"{row['relative_complex_peak']:.4g} | {row['leak']:.4g} |")
            lookups.append(lut)
            visible = abs(y[:,:2])>=abs(y[:,:2]).max()*.01
            for band,take in [('main',visible),('weak',~visible)]:
                if not take.any():
                    continue
                change = abs(errors['default'])-abs(errors[title])
                index = np.argmax(np.where(take,change,-np.inf))
                az,j = np.unravel_index(index,change.shape)
                fav = int(np.count_nonzero(take & (change<0)))
                other = int(np.count_nonzero(take & (change>0)))
                paired.append(f"| {g:g} | {ref} | {band} | {int(take.sum())} | {fav} | {other} | "
                    f"{change[az,j]:+.4f} | {az}° {('VV','HH')[j]} | {errors['default'][az,j]:+.4f} | "
                    f"{errors[title][az,j]:+.4f} |")
        cross += list(pairs(g,lookups,external,ours,title))
    return summary,paired,cross


def write(files,store,checked=False,sharp=False):
    prefix,revision = ('sharp',SHARP) if sharp else ('revised',REVISED)
    title = prefix.title()
    if not files:
        files = [ROOT/(prefix+'.jsonl')]
    if sharp:
        changes = ('It changes the convex crease threshold and which edges set the bulk size. '
                   'Both native binaries and the magnetic share are unchanged from the second pin. ')
    else:
        changes = 'It changes edge sizing and the magnetic share, keeping both native binaries. '
    ordinal = 'third' if sharp else 'second'
    timing = ('The third comparator shared the quota with low-priority numerical '
              'experiments, including volume solves during its long factorizations. '
              'The two implementations were timed on different occasions. The ratios '
              'include the effect of varying processor contention. ' if sharp else '')
    if not sharp and len(files)>1:
        timing = (
            'In particular the ×1.3 trial at 3 GHz shared the CPU quota with a packaged '
            'test and the ×0.87 trial with small numerical checks. These are wall times '
            'under that load. ')
    history = [r for r in read(ROOT/'matched.jsonl') if r['case']=='baseline']
    sources = ['current_runs','current_tight']+(['checked_runs'] if checked else [])
    core = [r for k in sources for r in read(ROOT/(k+'.jsonl'))
            if r['case']=='production']
    archive = restore()
    rows = [r for f in files for r in read(f)]
    assert len(rows)==len({(r['ghz'],r['factor']) for r in rows})
    assert all(r['rev']==revision for r in rows)
    assert all(any(r['tag']=='tight' and r['ghz']==g for r in core) for g in (1.5,3.,4.))
    completed = [r for r in rows if r['case']=='baseline']
    cpu = completed[0]['cpu']
    assert all(r['cpu']==cpu and r['system']=='linux' and r['threads']==4 for r in history+core+completed)
    data = audit(completed,store,archive,prefix)
    summary,paired,cross = tables(core,history,rows,data,archive,title)
    lines = ['# '+('Third' if sharp else 'Updated')+' external comparison on the finned body','',
        f'The comparator advanced during the study. Use `{revision}` as a {ordinal} external '
        f'pin. {changes}{title} denotes its defaults. × multiplies its bulk target length. First is '
        'the earlier [external default](MATCHED.md). Lowercase labels use the corresponding '
        '[FULL_WAVE configurations](CURRENT.md). Each solver constructs its own mesh from '
        'the same 100 inch GRIM assembly example.','',
        f'Linux x64 on {cpu}, four-core quota, four native and BLAS threads. One sweep '
        'per process, 360 equatorial azimuths, all polarizations. Wall time includes '
        'remeshing and final scoring and excludes imports and file I/O for the retrieved '
        'fields. Peak is process RSS in MiB. Timing can include brief lower-priority '
        f'development checks. {timing}See the [updated amplitudes]({prefix}_fields.csv) and '
        f'[each change over 1 dB against the original control]({prefix}_misses.csv).','',
        '**The absolute error is unknown.** Both original and tight controls are '
        'FULL_WAVE solutions and may share bias. See [CURRENT](CURRENT.md) for their '
        'settings, warnings and costs. Count each angle and co-polarization separately. '
        'Split at −40 dB relative to the control peak at each frequency. ΔF compares '
        'complex amplitudes to the same peak. Cross is absolute leakage in meters in '
        'the symmetry plane. The external solver supplies one cross channel, FULL_WAVE '
        'supplies both.','',
        '## All settings against each control','',
        '| GHz | Control | Run | Currents | Wall s | MiB | Main | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF / peak | Cross m |',
        '|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
        *summary,'','## Fastest settings passing on both controls','',
        'Use one fixed configuration per frequency for both controls. Band requires '
        'at least 99% within 1 dB and every sample within 3 dB through the floor. '
        'All also requires every weaker sample within 3 dB. The 3 dB only test drops '
        f'the 1 dB goal. {title} default sets six thresholds using the {prefix} default. '
        'Match fixes one external run and checks those same six criteria individually '
        'against both controls. A FULL_WAVE run must equal or improve its percentage, '
        'both maxima, both miss counts and peak-normalized complex discrepancy. '
        'A dash means no qualifying run in the experiment. Ratios divide external '
        'time and memory by FULL_WAVE time and memory.','',
        '| GHz | Criterion | External | FULL_WAVE | Time | Memory |',
        '|---:|:---|:---|:---|---:|---:|',*cross,
        '','## When is the external default closer?','',
        'For the two defaults compare absolute dB errors per sample. Lower counts '
        'the samples where FULL_WAVE has the smaller error. Higher counts the '
        'opposite. Max excess is the largest absolute error of FULL_WAVE minus '
        f'the corresponding absolute error of {title}, retaining the sign of the '
        'difference. The last two columns give signed RCS changes at that sample. '
        'Both references can share systematic errors with FULL_WAVE.','',
        f'| GHz | Control | Band | Samples | Lower | Higher | Max excess dB | Look | FULL_WAVE dB | {title} dB |',
        '|---:|:---|:---|---:|---:|---:|---:|:---|---:|---:|',*paired,
        '',f'## {title} solver costs','',
        'The plan and cap are in GiB. No execution or field comparison for a '
        'configuration above the allocation guard. See measured errors above.','',
        '| GHz | Scale | Currents | Plan GiB | Cap GiB | Mesh s | Fill s | Factor s | Fields s |',
        '|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        times = ' | '.join(f"{r[k+'_s']:.2f}" if r['case']=='baseline' else '–'
                           for k in ('mesh','fill','factor','fields'))
        lines.append(f"| {r['ghz']:g} | {r['factor']:g} | {r['dof']:,} | {r['estimated_GiB']:.3f} | "
                     f"{r['limit_GiB']:.2f} | {times} |")
    lines += ['','## Repeat in tools/FULL_WAVE','',
        'Use a trusted Git checkout with the base dependencies in [METHOD](../METHOD.md). '
        f'The following runs code from the {ordinal} pin. To rescore only, run the last '
        'command without `--collect`. First regenerate CURRENT with the corresponding '
        'set of runs. The earlier controls are reloaded from the '
        'committed fields or restored to scratch if needed.','',
        '~~~bash',f'git fetch --depth=1 --filter=blob:none --no-tags origin {revision}',
        'mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for f in files:
        lines.append('(')
        for r in read(f):
            lines.append(f"  python -m checks.equal {r['ghz']:g} {r['factor']:g} "
                         f"--limit {r['limit_GiB']:g} --{prefix} || exit")
        lines.append(') >'+str(f))
    lines += ['python -m checks.revised_report --collect '+('--sharp ' if sharp else '')+('--checked ' if checked else '')+' '.join(map(str,files)),'~~~','']
    (ROOT/(prefix.upper()+'.md')).write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    p.add_argument('files',type=Path,nargs='*')
    p.add_argument('--checked',action='store_true',help='Include checked sweeps archived in CURRENT')
    p.add_argument('--sharp',action='store_true',help='Use the third pinned comparator')
    a = p.parse_args()
    write(a.files,a.collect,a.checked,a.sharp)
