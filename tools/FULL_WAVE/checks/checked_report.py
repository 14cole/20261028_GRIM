"""Compare the two-grid indicators with both numerical controls on the rocket."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import numpy as np

from fullwave.review import read as read_grid
from .current_report import CSV,label
from .large_pec import load
from .matched_report import restore
from .prime_audit import flags
from .rocket_report import read


ROOT = Path('results')
DATA = ROOT/'checked_runs.jsonl'
SAMPLES = ROOT/'checked_samples.csv'


def archive(solved):
    with SAMPLES.open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['GHz','azimuth_deg']+[p+'_'+v+'_m' for p in ('VV','HH','VH','HV')
                                         for v in ('real','imag')])
        for r in solved:
            g = r['ghz']
            grid = read_grid(r['grid'],refined=True)
            for a,b in zip(grid.axes,[np.arange(360.),[0.],[g],['VV','HH','VH','HV']],strict=True):
                np.testing.assert_array_equal(a,b)
            x = load(label(r),CSV)
            np.testing.assert_array_equal(x,grid.field[:,0,0])
            previous = x-grid.delta[:,0,0]
            for i,row in enumerate(previous):
                w.writerow([g,i,*np.ascontiguousarray(row).view(float)])


def earlier(g):
    with SAMPLES.open(encoding='ascii') as f:
        rows = csv.reader(f)
        next(rows)
        values = np.array([r[1:] for r in rows if float(r[0])==g],float)
    assert values.shape==(360,9) and np.isfinite(values).all()
    np.testing.assert_array_equal(values[:,0],np.arange(360))
    return np.ascontiguousarray(values[:,1:]).view(complex)


def diagnose(r,old,warning,errors):
    name,g = label(r),r['ghz']
    x,c = load(name,CSV),earlier(g)
    assert x.shape==c.shape==(360,4)
    magnitude,local,s = flags(x,c)
    active = s.stronger>=s.peak*1.e-4
    d = r['details']
    assert d['check_main_samples']==int(s.main.sum())
    assert d['check_over_3db_count']==int((s.main&(abs(s.db)>3.)).sum())
    assert d['check_weak_over_3db_count']==int((~s.main&(abs(s.db)>3.)).sum())
    for ref,y in [('original',old[g,'reference']),('tight',load(f'tight-{g:g}',CSV))]:
        y = y[:,:2]
        peak = abs(y).max()
        floor = abs(y)>=.01*peak
        for grid,fields in [('coarse',c),('fine',x)]:
            err = 20*np.log10(np.maximum(abs(fields[:,:2])/peak,1.e-15)/np.maximum(abs(y)/peak,1.e-15))
            over = abs(err)>3.
            for i,j in np.argwhere(over):
                errors.writerow([g,ref,grid,i,['VV','HH'][j],err[i,j],int(not floor[i,j]),
                                 s.db[i,j],s.relative[i,j],int(active[i,j]),
                                 int(magnitude[i,j]),int(local[i,j])])
            for band,mask in [('band',floor),('weak',~floor)]:
                missed = over&mask
                quiet = mask&~local
                warning.append(f"| {g:g} | {ref} | {grid} | {band} | {mask.sum()} | "
                               f"{(local&mask).sum()} | {missed.sum()} | {(missed&magnitude).sum()} | "
                               f"{(missed&local).sum()} | {(missed&quiet).sum()} | "
                               f"{abs(err[quiet]).max(initial=0.):.4f} |")
    default = load(f'default-{g:g}',CSV)
    return (f"| {g:g} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {d['coarser']['dof']:,} | "
            f"{d['dof']:,} | {d['mesh_comparison']['edge_ratio']:.4f} | "
            f"{abs(default-c).max()/abs(c).max():.4g} | {abs(s.db[s.main]).max(initial=0.):.4f} | "
            f"{abs(s.db[~s.main]).max(initial=0.):.4f} | {abs(s.delta).max()/s.peak:.4g} | "
            f"{len(d['alerts'])} |")


def write(collect):
    data = read(DATA)
    assert len(data)==3 and {r['ghz'] for r in data}=={1.5,3.,4.}
    assert all(r['options']==dict(verify=True,threads=4) and r['threads']==4 and
               r['system']=='linux' and r['cpu']==data[0]['cpu'] for r in data)
    solved = [r for r in data if r['case']=='production']
    if collect:
        archive(solved)
    old = restore()
    warnings = []
    out = ['# Did the finned-body check identify the misses?','',
       f"Linux x64 on {data[0]['cpu']}, four-core quota and four BLAS and native workers. "
       'Use the public verify option and both numerical controls from [CURRENT](CURRENT.md). '
       'The 100 inch assembly rocket uses VV and HH at every integer azimuth in the '
       'equatorial cut. Include the cost of both meshes, all four fields and diagnostics. '
       'RSS is the peak process footprint. The regular default can interpolate angles '
       'while verification requests the complete cut directly. Compare its complex field '
       'against the first grid using the first peak. Edge ratio is the area-weighted RMS '
       'longest edge on grid two divided by that on grid one. The two maxima use the '
       'live floor across all channels including cross-polar nulls.','',
       '| GHz | Wall s | MiB | First dof | Second dof | Edge ratio | Δ default / peak | Band change dB | Weak change dB | Grid ΔF / peak | Alerts |',
       '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'checked_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['GHz','control','mesh','azimuth_deg','channel','signed_error_dB','weak',
                    'grid_change_dB','local_complex_ratio','above_noise','magnitude_flag','either_flag'])
        out.extend(diagnose(r,old,warnings,w) for r in solved)
    for r in data:
        if r['case']=='refused':
            out += ['',f"* {r['ghz']:g} GHz stopped in {r['seconds']:.2f} s at {r['peak_MiB']:.1f} MiB. {r['reason']}"]
    out += ['','## Individual alerts on VV and HH','',
        'Score each mesh against the control alone. Through the −40 dB control floor '
        'and below, count the differences above 3 dB. Flags are computed only from '
        'the two recorded grids, using the larger local amplitude and the fine peak. '
        'Above the −80 dB noise floor, the magnitude flag uses 1 dB through the main '
        'floor and 3 dB below. Either includes the [complex test](COHERENCE.md). '
        'Show all flags, misses, misses found by each test, remaining misses, and '
        'the largest absolute discrepancy at any quiet sample. Global warnings are '
        'excluded from this sample test. A zero quiet maximum can mean no quiet samples. '
        'The controls can have errors too.','',
        '| GHz | Control | Mesh | Group | Samples | Flags | >3 dB | Magnitude | Either | Unflagged | Worst quiet dB |',
        '|---:|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|',*warnings,'',
        'See [all misses](checked_misses.csv), [first grids](checked_samples.csv), '
        '[final fields](current_fields.csv) and [full diagnostics](checked_runs.jsonl).','',
        '## Repeat in tools/FULL_WAVE','',
        'Follow CURRENT for the historical fields and collect that report including '
        'the checked runs before using `--collect` below. To use the committed data '
        'run the final line without `--collect`.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'python -m checks.current checked >results/checked_runs.jsonl',
        'python -m checks.current_report --collect results/current_runs.jsonl results/current_tight.jsonl results/checked_runs.jsonl --external results/equal.jsonl results/equal_more.jsonl',
        'python -m checks.checked_report --collect','~~~','']
    (ROOT/'CHECKED.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
