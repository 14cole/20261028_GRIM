"""One final pass over public PEC settings, scored only from stored complex fields."""
from argparse import ArgumentParser
import csv
import json

import numpy as np

from .audit import RESULTS, audit, compare, csv_fields, independent, records, require


SETTINGS = {'delivery':'default','deliveryRim':'lean','deliveryCoarse':'coarse'}
EXPECTED = [(tag,g) for tag in SETTINGS for g in (1.5,3.,4.)]


def label(row):
    return f"{row['tag']}-{row['ghz']:g}"


def archive(fresh):
    path = RESULTS/'delivery_fields.csv'
    with path.open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','az_deg']+[f'{p}_{q}_m' for p in ('VV','HH','VH','HV') for q in ('real','imag')])
        for row in fresh:
            x = np.load(row['save'],allow_pickle=False)
            require(x.shape==(360,4) and x.dtype==complex and np.isfinite(x).all(),'Bad complete sweep')
            for i,v in enumerate(x):
                w.writerow([label(row),i,*np.ascontiguousarray(v).view(float)])


def comparison(lookup,ghz):
    """Present both controls separately, ranking against each on each criterion."""
    options = []
    lines = []
    matched = []
    labels = ['first','revised','sharp']
    for source in labels+list(SETTINGS)+['checked']:
        if ('metal',ghz,source,'original') not in lookup:
            continue
        a,b = [lookup['metal',ghz,source,ref] for ref in ('original','tight')]
        if source in SETTINGS:
            options.append((a,b))
        def row(r):
            return (f"{r['pct_1dB']:.2f}% | {r['over_3dB']} | {r['worst_dB']:.4f} | "
                    f"{r['weak_over_3dB']} | {r['weak_worst_dB']:.4f} | {r['relative_complex_peak']:.4g}")
        lines.append(f"| {ghz} | {source} | {a['seconds']:.2f} | {a['peak_MiB']:.1f} | {row(a)} | {row(b)} |")
    for source in labels:
        if ('metal',ghz,source,'original') not in lookup:
            continue
        a,b = [lookup['metal',ghz,source,ref] for ref in ('original','tight')]
        subset = [x for x,y in options if compare(x,a) and compare(y,b)]
        if not subset:
            matched.append(f"| {ghz} | {source} | – | – | – |")
        else:
            best = min(subset,key=lambda x:x['seconds'])
            matched.append(f"| {ghz} | {source} | {best['method']} | {a['seconds']/best['seconds']:.2f}× | "
                           f"{a['peak_MiB']/best['peak_MiB']:.2f}× |")
    return lines,matched


def write(collect=False):
    fresh = records('delivery_runs')
    require([(r['tag'],r['ghz']) for r in fresh]==EXPECTED,'Missing release measurement')
    require(all(r['case']=='production' for r in fresh),'Incomplete release solve')
    old = {(r['tag'],r['ghz']):r for r in records('current_runs')}
    if collect:
        archive(fresh)
    fields,earlier,first = csv_fields('delivery_fields'),csv_fields('current_fields'),csv_fields('matched_fields',2)
    require(set(fields)==set(map(label,fresh)),'Missing or unexpected fields')
    lookup = audit()
    cpu, = {r['cpu'] for r in fresh}
    require(all(r['threads']==4 and r['system']=='linux' for r in fresh),'Mixed environments')
    lines = ['# Retiming the public settings after optimization','',
        f'Linux x64, {cpu}, four-core quota, four BLAS and native workers. One fresh process '
        'per public solve. The 100 inch GRIM rocket, all four polarizations, 360 monostatic '
        'azimuths on the zero elevation cut. Time includes meshing and scoring. MiB is peak '
        'process RSS. The jobs share a host with development work. These are single observations. '
        'Other loads and changes in sustained CPU clock affect the ratios.','',
        'Delivery, deliveryRim and deliveryCoarse repeat **default**, **lean** and **coarse** '
        'from [CURRENT](CURRENT.md) with matching options. Checked adds the second resolution '
        'where available. Compare to the first, revised and sharp external defaults in '
        '[MATCHED](MATCHED.md), [REVISED](REVISED.md) and [SHARP](SHARP.md). The external '
        'solver runs remain pinned to those measurements. [New fields](delivery_fields.csv), '
        '[raw timings and diagnostics](delivery_runs.jsonl), [every new co-polar error](delivery_errors.csv).','',
        '## Changed computational path','',
        'Compare the same settings on the two FULL_WAVE revisions. Keep the largest absolute '
        'field difference in meters across every channel. Band and weak are maximum co-polar '
        'dB differences through and below 40 dB down from the previous peak. Agreement here '
        'does not test spatial accuracy.','',
        '| GHz | Run | Currents | Prior s | s | MiB | Estimate s | Mesh s | Integration s | Reduction s | '
        'Compression s | Factor s | Solve s | Residual | ΔF m | Band | Weak |',
        '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (RESULTS/'delivery_errors.csv').open('w',newline='',encoding='ascii') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow(['tag','GHz','control','angle_deg','channel','signed_dB','weak','error_m'])
        for r in fresh:
            tag,g = r['tag'],r['ghz']
            prior = old[SETTINGS[tag],g]
            require(r['options']==prior['options'],'Settings drift')
            d = r['details']
            require(d['dof']==prior['details']['dof'],'Discretization size changed')
            t = d['times']
            x = fields[label(r)]
            earlier_field = earlier[label(prior)]
            delta = abs(x-earlier_field).max()
            s = independent(x,earlier_field)
            lines.append(f"| {g:g} | {tag} | {d['dof']:,} | {prior['seconds']:.2f} | {r['seconds']:.2f} | "
                f"{r['peak_MiB']:.1f} | {d['estimated_seconds']:.2f} | {d['mesh_seconds']:.2f} | "
                f"{t.get('assembly',0.):.2f} | {t.get('reduction',0.):.2f} | {t.get('compression',0.):.2f} | "
                f"{t.get('factor',0.):.2f} | {t.get('solve',0.):.2f} | {d['relative_residual']:.4g} | "
                f"{delta:.4g} | {s['worst_dB']:.5g} | {s['weak_worst_dB']:.5g} |")
            for ref,y in [('original',first[str(float(g)),'reference']),('tight',earlier[f'tight-{g:g}'])]:
                truth = y[:,:2]
                z = x[:,:2]
                peak = abs(truth).max()
                db = 20*np.log10(np.maximum(abs(z),peak*1.e-15)/np.maximum(abs(truth),peak*1.e-15))
                for (az,k),v in np.ndenumerate(db):
                    w.writerow([tag,g,ref,az,('VV','HH')[k],v,int(abs(truth[az,k])<.01*peak),abs(z[az,k]-truth[az,k])])
    lines += ['','## Two mesh controls','',
        'Neither control is independent truth. Within each control split at its own VV and HH '
        'peak minus 40 dB. Give the in-band fraction within 1 dB, in-band count over 3 dB and '
        'maximum, weak count over 3 dB and maximum, and largest complex co-polar error divided '
        'by peak. The independent [audit](ACCEPTANCE.md) reads the real and imaginary '
        'components again and recomputes each score.','',
        '| GHz | Method | s | MiB | Original ≤1 | >3 | Max | Weak >3 | Max weak | ΔF | '
        'Tight ≤1 | >3 | Max | Weak >3 | Max weak | ΔF |',
        '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    matches = []
    for g in ('1.5','3','4'):
        scores,criteria = comparison(lookup,g)
        lines += scores
        matches += criteria
    lines += ['','## Matching each external default','',
        'A setting must match or improve all six measures for **each** control. Choose the '
        'fastest eligible one from the three new timings. Divide the external time and '
        'memory by its time and memory. A dash means the tested settings did not qualify. '
        'This selection is retrospective. An external solver can itself fail the accuracy goal.','',
        '| GHz | External | Matched setting | Time | Memory |',
        '|---:|:---|:---|---:|---:|',*matches,'','## Repeat in tools/FULL_WAVE','',
        'Use the retained controls, or first reproduce the referenced reports. '
        'Omit `--collect` to rebuild the tables from committed fields.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4','(']
    for r in fresh:
        opts = json.dumps(r['options'],separators=(',',':'))
        lines.append(f"  python -m checks.current {r['tag']} --ghz {r['ghz']:g} --options '{opts}' || exit")
    lines += [') >results/delivery_runs.jsonl','python -m checks.delivery_report --collect',
              'python -m checks.audit --write','~~~','']
    (RESULTS/'DELIVERY.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
