"""Check cutting a large direction set into bounded groups and reusing solved pivots."""
from argparse import ArgumentParser
import csv
from unittest.mock import patch
from pathlib import Path

import numpy as np

from . import ellipsoid
from .moment_report import ROOT,read,target,CHANNELS,R,C0
from .ray_trial import TESTS,STRATEGIES,setup
from .volume_series_report import error

FILE = ROOT/'rays.npz'


def truth(name,job):
    if name=='turn':
        return target(name)[:,None]
    az,el = job['azimuths'],job['elevations']
    with patch.object(ellipsoid,'directions',return_value=(az,el,None)):
        f = [ellipsoid.target('tilted',x,True)[0]
             for x in np.array(job['frequencies'])*1.e9*(2.*np.pi*R/C0)]
    return np.column_stack([a.ravel() for a in f]).reshape(len(az),len(el),4,-1).transpose(0,1,3,2)


def metric(row,mode,reference,field,exact,job,sink):
    def view(value):
        assert value.shape==exact.shape and np.isfinite(value).all()
        return value.reshape(-1,*value.shape[-2:])
    a,b,c = map(view,(reference,field,exact))
    m = error(b,c)
    d = error(b,a)
    change = abs(d['db'][~m['zeros']]).max(initial=0.)
    az,el,ghz = job['azimuths'],job['elevations'],job['frequencies']
    for i,j,q in np.argwhere(~m['zeros']&((abs(m['db'])>1.)|(abs(d['db'])>.05))):
        t,e = divmod(i,len(el))
        sink.writerow([row['name'],mode,ghz[j],az[t],el[e],CHANNELS[q],
                       int(m['main'][i,j,q]),abs(b[i,j,q]),abs(c[i,j,q]),
                       m['db'][i,j,q],d['db'][i,j,q]])
    weak = f"{m['dark']:.6g}" if np.any(m['weak']) else '–'
    return (f"| {row['name']} | {mode} | {m['main'].sum():,} | {m['weak'].sum():,} | "
            f"{m['pct']:.3f} | {m['band']:.5g} | {weak} | {m['off']}/{m['missed']} | "
            f"{m['leak']:.3g} | {m['peak']:.4g} | {change:.4g} | {d['peak']:.3g} |")


def work(r):
    info = r['details']
    batches = [s for f in info for s in f.get('direction_basis',{}).get('batches',[])]
    solved = sum(q.get('rank',0)>0 for q in batches)
    reuse = sum(q.get('reused',0)>0 for q in batches)
    num = sum(q['installed'] for q in batches)
    extra = sum(q['solves'] for q in batches)
    res = max(d['relative_residual'] for d in info)
    alerts = sum(bool(d['alerts']) for d in info)
    p = r['profile']['product']
    return (f"| {r['name']} | {r['mode']} | {solved}/{reuse} | {num:,}/{extra} | "
            f"{p['calls']:,} | {p['cpu_s']:.3f} | {res:.3g} | {alerts} | "
            f"{r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} |")


def key(r):
    return f"ray_{r['mode']}_{r['name']}"


def run(collect,ship):
    modes = STRATEGIES+(('ship',) if ship else ())
    rows = [r for m in modes for r in read(ROOT/f'ray_{m}.jsonl')]
    tests = {(r['name'],r['mode']):r for r in rows}
    assert len(tests)==len(rows)==len(TESTS)*len(modes)
    cpu = rows[0]['cpu']
    assert all(r['system']=='linux' and r['cpu']==cpu and r['threads']==1 for r in rows)
    if collect:
        np.savez_compressed(FILE,**{key(r):np.load(Path('scratch')/(key(r)+'.npy')) for r in rows})
    speeds,accuracy = [],[]
    with np.load(FILE) as fields,(ROOT/'ray_misses.csv').open('w',newline='',encoding='ascii') as log:
        w = csv.writer(log,lineterminator='\n')
        w.writerow(['case','method','GHz','azimuth','elevation','channel','main',
                    'field_m','control_m','error_dB','change_dB'])
        for name in TESTS:
            job = setup(name)
            y = truth(name,job)
            x = fields[key(tests[name,'separate'])]
            for m in modes:
                r = tests[name,m]
                speeds.append(work(r))
                accuracy.append(metric(r,m,x,fields[key(r)],y,job,w))
    lines = [
        '# Bounded batches of volume incident waves','',
        'The planned number of angular samples excludes extra direct checks '
        'near polarization nulls. That second set can exceed the original '
        'basis reservation. Also consider direct cuts or grids with more '
        'than 256 directions. Keep the same maximum batch size. Compare '
        'ways of fitting the extra directions into it.','',
        '* Separate is the [first released basis](MOMENTS.md). Skip the '
        'predictor on oversized batches.',
        '* Partition uses as few nearly equal consecutive groups as the '
        'preflight bound allows. Find new pivots separately in every group.',
        '* Retain keeps the first successful set of pivots on this grid at '
        'this frequency. Try its representation for the next group. Reject '
        'an extrapolation with absolute coefficient sum above 16 or '
        'unscaled tensor-column residual above 1e−10. On rejection solve '
        'the new columns without that direction start.',
        '* Spread uses the same reuse test, with stride equal to the group '
        'count. A complete azimuthal cut is then represented from the first '
        'group. Undo the permutation before returning the fields.','',
        'Each of these four tests applies the original FFT operator to '
        'every predicted current. Turn repeats the transformed sphere from '
        '[the incident tests](MOMENTS.md) on six frequencies and 720 '
        'monostatic azimuths. Direct uses the tilted ellipsoid on two '
        'frequencies and a 360-point cut. Space uses the same material and '
        '65 azimuths by five elevations. Both purposely force eight cells '
        'along the longest side and disable angular interpolation. Retain '
        'their discretization misses.','',
        *([f'Ship is the public solver at `{ship}`. It also uses stride, '
           'checks the stored FFT responses on the same grid and tries to '
           'find new pivots when an old set fails. See [the method]'
           '(../METHOD.md#combining-the-verified-operator-responses) for the '
           'additional residual checks.',''] if ship else []),
        f'Linux x64, {cpu}. One low-priority worker and BLAS thread per case '
        'on a shared four-core quota with other jobs. A fresh process for '
        'each case. Count the batches with new and with reused pivots, the '
        'proposed starts and starts needing further iteration, all FFT '
        'products and their CPU time, the worst relative solver residual, '
        'frequencies with alerts, total solve wall and CPU time and peak RSS.','',
        '| test | method | new/reused | proposals/further | products | product CPU s | '
        'residual | alerts | wall s | CPU s | MiB |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*speeds,'',
        'Use the exact transformed-sphere series or static ellipsoid dipoles. '
        'Score using the joint peak at each frequency. Separate the top 40 dB '
        'from weaker samples. At analytic zeros within 1e−12 of peak report '
        'absolute leakage in meters. ΔF uses the largest complex error over '
        'peak. Changes compare to separate. See [the arrays](rays.npz) and '
        '[samples above 1 dB or 0.05 dB change](ray_misses.csv).','',
        '| test | method | main | weak | % within 1 dB | worst dB | weak dB | '
        '>3 | leak m | ΔF | change dB | ΔF change |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',
        *accuracy,'','## Repeat from tools/FULL_WAVE','','```bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mkdir -p scratch/moment_edition',
        'git archive 5868548 -- fullwave | tar -xf - -C scratch/moment_edition',
        'export PYTHONPATH="$PWD/scratch/moment_edition:$PWD"']
    for mode in modes:
        if mode=='ship':
            lines += [f'git archive {ship} -- fullwave | tar -xf - -C scratch/moment_edition']
        lines += ['for c in turn direct space; do',
                  f'  nice -n 19 python -P -m checks.ray_trial "$c" {mode} || exit',
                  f'done >results/ray_{mode}.jsonl']
    lines += ['unset PYTHONPATH','python -m checks.ray_report --collect'+
              (' --ship '+ship if ship else ''),'```','']
    (ROOT/'RAYS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('--collect',action='store_true')
    parser.add_argument('--ship')
    run(**vars(parser.parse_args()))
