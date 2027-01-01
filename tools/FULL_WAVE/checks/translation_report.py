"""How well does the PEC translation identity detect inaccurate currents?"""
from argparse import ArgumentParser
from collections import defaultdict
import csv
from pathlib import Path

import numpy as np

from .rocket_report import read
from .shape_cases import CASES,SETTINGS,key
from .shape_report import VALUES as VARIATION
from .volume_series_report import error


ROOT = Path('results')
VALUES = ROOT/'translation.npz'
MISSES = ROOT/'translation_misses.csv'
MODES = ('parallel','vector','remesh')


def pack(rows):
    archive = {}
    for a in rows:
        if a['case']=='refused':
            continue
        tag = a['label']
        with np.load(Path('scratch')/f'translation-{tag}.npz') as f:
            archive.update({tag+'_'+k:f[k] for k in f.files})
    np.savez_compressed(VALUES,**archive)


def inspect(r,data,control,summary,writer):
    tag = r['label']
    def v(from_,kind):
        x = from_[tag+'_'+kind]
        assert np.isfinite(x).all()
        return x
    f,y = v(data,'field'),v(data,'reference')
    az,el = v(data,'az'),v(data,'el')
    assert f.shape==(len(az),4) and y.shape==(len(az),2) and az.shape==el.shape
    np.testing.assert_array_equal(y,v(control,'reference'))
    np.testing.assert_allclose(f,v(control,'base'),atol=1.e-12*abs(f).max(),rtol=1.e-10)
    np.testing.assert_array_equal(az,v(control,'azimuth'))
    np.testing.assert_array_equal(el,v(control,'elevation'))
    trials = [abs(a[:,:2]) for a in
              [v(data,'change'),v(data,'vector'),v(control,'surface')]]
    assert np.all(trials[0]<=trials[1]+1.e-12*abs(f).max())
    m = error(f[:,None,:2],y[:,None,:])
    band,weak,db = [m[k][:,0] for k in ['main','weak','db']]
    bad = abs(db)>3.
    good = abs(db)<=1.
    for group,b in [('main',band),('weak',weak)]:
        for setting in ('all',r['size'],r['name']):
            for name,d in zip(MODES,trials):
                for threshold in [1,3]:
                    test = d>abs(f[:,:2])*(1.-10.**(-threshold/20.))
                    o = summary[group,setting,name,threshold]
                    quiet = b&~test
                    o['count'] += int(b.sum())
                    o['flags'] += int((b&test).sum())
                    o['good'] += int((b&good).sum())
                    o['bad'] += int((b&bad).sum())
                    o['false'] += int((b&good&test).sum())
                    o['miss'] += int((quiet&bad).sum())
                    o['worst'] = max(o['worst'],float(abs(db[quiet]).max(initial=0.)))
    for i,j in np.argwhere(~good&(band|weak)):
        writer.writerow([tag,az[i],el[i],('VV','HH')[j],int(weak[i,j]),db[i,j],
                         abs(f[i,j]),abs(y[i,j]),*[a[i,j] for a in trials]])
    return (f"| {tag} | {r['dof']:,} | {r['directions']} | {r['seconds']:.2f} | "
            f"{r['cpu_s']:.2f} | {r['test_s']:.3g} | {r['peak_MiB']:.1f} | "
            f"{m['pct']:.3f} | {m['off']} | {m['band']:.5g} | {m['missed']} | "
            f"{m['dark']:.5g} | {m['peak']:.4g} | {r['max_parallel']:.4g} | "
            f"{r['max_vector']:.4g} |")


def write(collect):
    inputs = [ROOT/f'translation_{s}.jsonl' for s in SETTINGS]
    rows = [r for path in inputs for r in read(path)]
    expected = {key(n,g,s) for s in SETTINGS for n in CASES for g in CASES[n]}
    assert len(expected)==len(rows) and {r['label'] for r in rows}==expected
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' and r['threads']==1 for r in rows)
    if collect:
        pack(rows)
    summary = defaultdict(lambda:defaultdict(int))
    cases,refused,totals,cmd = [],[],[],[]
    with np.load(VALUES) as a,np.load(VARIATION) as b,MISSES.open('w',encoding='ascii',newline='') as out:
        writer = csv.writer(out,lineterminator='\n')
        writer.writerow(['setting','azimuth','elevation','channel','weak','error_dB',
                         'computed_m','reference_m',*[s+'_m' for s in MODES]])
        for r in rows:
            if r['case']=='refused':
                refused.append(f"* {r['label']} refused after {r['seconds']:.1f} s, "
                               f"{r['peak_MiB']:.1f} MiB. {r['reason']}")
                continue
            cases.append(inspect(r,a,b,summary,writer))
    for group in ('main','weak'):
        for setting in ['all',*SETTINGS,*CASES]:
            for name in MODES:
                for threshold in [1,3]:
                    o = summary[group,setting,name,threshold]
                    if not o['count']:
                        continue
                    totals.append(f"| {group} | {setting} | {name} | {threshold} | {o['count']:,} | "
                                  f"{o['flags']:,} | {o['false']:,} / {o['good']:,} | "
                                  f"{o['miss']} / {o['bad']} | {o['worst']:.5g} |")
    for path in inputs:
        cmd.append('(')
        for r in read(path):
            cmd.append(f"  nice -n 19 python -m checks.translation_test {r['name']} {r['ghz']:g} {r['size']} || exit")
        cmd.append(') >'+path.as_posix())
    link = lambda g:summary[g,'all','vector',1]
    results = []
    for g in ('main','weak'):
        o = link(g)
        results.append(f"On the {g} set it flags {o['flags']:,} of {o['count']:,} channels, "
                       f"including {o['false']:,} within 1 dB. It misses {o['miss']} of "
                       f"{o['bad']} errors above 3 dB. The largest quiet error is "
                       f"{o['worst']:.5g} dB.")
    lines = [
        '# Using translation as a check on monostatic fields','',
        '## What the full vector catches at a 1 dB threshold','',
        ' '.join(results),'',
        '### Identity','',
        'Displacing a PEC surface along a constant vector t multiplies its '
        'monostatic field by exp(2jk r·t). Differentiate all three components '
        'independently. The [normal motion formula](NORMAL_MOTION.md) predicts','',
        '~~~text','g = ∫ n (k² Jᵦ·Jₐ − div Jᵦ div Jₐ) dS / (8πjk) = r Fᵦₐ.','~~~','',
        'Use complete currents recovered from mirror sectors, unit flux halves and '
        'exact second moments on flat panels. Use ordinary bilinear products. '
        'In each look transform both polarizations back from the symmetry sector '
        'before computing the length of the residual. Neither a closed PEC sheet '
        'with corners nor a discretized current is guaranteed to satisfy the smooth '
        'derivation. Even an exact translation derivative of a numerical solution '
        'would be insensitive to a fixed error in its amplitude. Keep the original '
        'fields. This experiment tests a warning only.','',
        'Parallel uses |r·g−F|. Vector uses ‖g−rF‖. Remesh uses the absolute '
        'twelve-site nearest-surface correction from the independent normal motion '
        'run. The alarm at D dB uses a discrepancy above (1−10^(−D/20))|F| '
        'with F computed. No reference enters that threshold. Count VV and HH '
        'separately against the exact series or the GHOST control. Main includes '
        'the peak through −40 dB per case. Weak continues down to 1e−12 of peak '
        'amplitude, exclusive. False counts flagged looks within 1 dB. Miss '
        'counts unflagged looks more than 3 dB off. Quiet shows the maximum '
        'absolute error on all unflagged looks, zero for an empty set.','',
        '| set | group | test | D | looks | flags | false / good | miss / bad | quiet dB |',
        '|---|---|---|---:|---:|---:|---:|---:|---:|',*totals,'',
        '## Cost and reference error','',
        f'Linux x64, {cpu}, one low-priority worker on a shared four-core quota, '
        'one process per row. Wall and CPU seconds include mesh, field, diagnostic '
        'and export. Test time covers the last current calculation and frame '
        'transformation. Peak process RSS in MiB. ΔF is maximum complex error '
        'divided by reference peak. P and V are maximum parallel and vector '
        'discrepancy divided by computed peak, including cross-polar terms. '
        '[Fields](translation.npz) and [looks outside 1 dB](translation_misses.csv).','',
        '| setting | currents | directions | wall s | CPU s | test s | MiB | main % ≤1 | >3 | max dB | weak >3 | weak max dB | ΔF | P | V |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*cases,'',*refused,'',
        '## Repeat from tools/FULL_WAVE','',
        'Run the normal motion reproduction first to prepare the same reference '
        'fields and the remesh comparator.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        *cmd,'python -m checks.translation_report --collect','~~~','']
    (ROOT/'TRANSLATION.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
