"""Compare complete sweeps across panel divisions and coarsened coordinates."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np

from .inverse_report import FIELDS as DENSE, command
from .large_pec import collect,load
from .rocket_report import read
from .rocket_suite import detail

ROOT = Path('results')
FIELDS = 'coordinate_fields.csv'


def label(r):
    return Path(r['save']).stem.removeprefix('coords-').replace('-rocket-','-')


def repeat(r):
    trial = r['trial']
    args = [trial['layout']]+['--'+name for name in ('old','short','late') if trial[name]]
    return 'python -m checks.coordinate_trial '+' '.join(args)+' '+command(r).split('checks.legacy_measure ')[1]


def write(files,store):
    groups = [read(path) for path in files]
    rows = [r for g in groups for r in g]
    assert len({label(r) for r in rows})==len(rows)
    assert all(r['threads']==4 and r['system']=='linux' and r['cpu']==rows[0]['cpu'] for r in rows)
    data = {label(r):r for r in rows if r['case']=='production'}
    if store:
        collect(data,FIELDS)
    out = ['# Reducing the cost of long interactions over a complete sweep','',
       f"Linux x64 on {rows[0]['cpu']}, four-core quota and four native and BLAS workers. "
       'Run 360 monostatic azimuths on the 100 inch rocket in fresh processes, using the '
       'original [mesh ordering](../METHOD.md). Loaded is a scalar surface impedance of '
       '100 + 15j Ω. Report peak RSS in MiB. GB and MB are decimal. Seconds include '
       'remeshing, all factorizations, fields and numerical diagnostics. Short developer '
       'tests can overlap the timed processes.','',
       'Rows uses the original matrix assembly. Joint assigns whole source leaves and '
       'divides the kernel by columns. An s suffix enables the [short coordinate search]'
       '(PANELS.md) after the distance and interpolation tests pass. Repeat uses rows '
       'again. Shortening can change ranks, residuals, subsequent merges and factor '
       'cost. Compare the entire run and check the [complex fields](coordinate_fields.csv).','',
       'For 4 GHz compare VV and HH with the [double-precision disk solve](INVERSE.md). '
       'At 6 GHz compare with rows on the same discretization. Give maximum absolute '
       'changes in dB in the band down to −40 dB from the joint comparison peak and '
       'in weaker looks. ΔF / peak is the maximum complex error on both co-polarizations '
       'divided by that peak. Give cross-channel leakage at symmetry nulls in meters. '
       'These tests isolate numerical changes on a fixed mesh. All methods can share '
       'physical errors.','',
       '| Run | Currents | Wall s | MiB | Peak GB on disk | Rows / wall | Residual | Band dB | Weak dB | ΔF / peak | Cross m | Interior |',
       '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    profiles,stats,alerts,against = [],[],[],[]
    for group in groups:
        first = group[0]
        assert first['trial']['layout']=='rows' and not first['trial']['short']
        control = load(label(first),FIELDS)
        ref = load('disk-4',DENSE) if first['ghz']==4 else control
        for r in group:
            name = label(r)
            assert all(r[k]==first[k] for k in ('options','model','ghz','name'))
            if name not in data:
                alerts.append(f"* {name} stopped at {r['seconds']:.2f} s and {r['peak_MiB']:.1f} MiB. {r['reason']}")
                continue
            x = load(name,FIELDS)
            assert x.shape==(360,4) and np.isfinite(x).all()
            a,b = detail(x,ref),detail(x,control)
            if r['comparison']!='unscored':
                for k in ('worst_dB','weak_worst_dB','relative_complex_peak'):
                    np.testing.assert_allclose(a[k],r[k],rtol=1.e-10,atol=1.e-10)
            d = r['details']
            assert d['dof']==first['details']['dof'] and d['sizes']==first['details']['sizes']
            t,h = d['times'],d['hierarchy']
            c = r['coordinates']
            assert c['accepted']+c['memory_skips']+c['declined']==c['trials']
            assert c['worst_projection']<=.65*h['tolerance'] and c['worst_estimate']<=.5*h['tolerance']
            io = h.get('scratch_io',{})
            assert io.get('live_bytes',0)==0
            out.append(f"| {name} | {d['dof']:,} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                f"{io.get('peak_bytes',0)/1.e9:.4g} | {first['seconds']/r['seconds']:.3f}× | "
                f"{d['relative_residual']:.4g} | {a['worst_dB']:.4g} | {a['weak_worst_dB']:.4g} | "
                f"{a['relative_complex_peak']:.4g} | {abs(x[:,2:]).max():.4g} | {d['interior']['max_field']:.4g} |")
            timers = ('assembly','reduction','compression','expand','interpolation','early_merge','factor','solve')
            times = ' | '.join(f"{t.get(k,0.):.2f}" for k in timers)
            profiles.append(f"| {name} | {times} | {h['max_rank']} | {h['piece_bytes']/1.e6:.2f} | "
                            f"{h['factor_bytes']/1.e6:.2f} |")
            stats.append(f"| {name} | {c['trials']} | {c['accepted']} | {c['memory_skips']} | "
                f"{c['declined']} | {c['seconds']:.2f} | {c['input_bytes']/1.e6:.2f} | "
                f"{c['short_bytes']/1.e6:.2f} | {c['stored_bytes']/1.e6:.2f} | "
                f"{c['worst_estimate']:.4g} | {c['worst_projection']:.4g} |")
            against.append(f"| {name} | {b['above_floor']} | {b['worst_dB']:.4g} | "
                f"{b['worst_az']} {b['channel']} | {b['weak_worst_dB']:.4g} | "
                f"{b['relative_complex_peak']:.4g} | {abs(x-control).max():.4g} |")
            alerts.extend(f'* {name} — {msg}' for msg in d['alerts'])
    out += ['','## Where time went','',
        'Expansion includes the short-coordinate work and replaces some ordinary '
        'compression. Timers can overlap. Operator MB records the assembled strips. '
        'Factor MB sums factor sizes over sectors. Neither column is peak RSS.','',
        '| Run | Integrate s | Reduce s | Compress s | Expand s | Interpolate s | Merge s | Factor s | Solve s | Max rank | Operator MB | Factor MB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*profiles,
        '','## Checks of the short coordinates','',
        'For accepted rectangles sum the uncompressed input, the shortened input and '
        'the final Q and V. Trials exclude shapes that fail the geometry or precision '
        'cutoffs. Skip means the workspace check prevented the trial. Reject means '
        'a failed numerical check or rank limit. Either outcome uses direct expansion. '
        'Estimate and lift are the largest accepted relative error estimate and '
        'random projection of the reconstructed far part, respectively.','',
        '| Run | Trials | Accepted | Skip | Reject | Search s | Input MB | Short MB | Stored MB | Estimate | Lift |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*stats,
        '','## Differences from rows','',
        'Give the azimuth in degrees and channel of the worst in-band change. '
        'At 6 GHz this repeats the same reference. The last column uses all four channels.','',
        '| Run | Band | Worst dB | At | Weak dB | ΔF / peak | Maximum ΔF m |',
        '|:---|---:|---:|:---|---:|---:|---:|',*against,
        '','## Solver alerts','',*(alerts or ['None.']),
        '','## Repeat in tools/FULL_WAVE','',
        'Run in order. Omit `--collect` to rescore from the committed field tables.','',
        '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'python -c "import numpy as np; from checks.large_pec import load; '
        "np.save('scratch/inverse-disk-rocket-4.npy',load('disk-4','inverse_fields.csv'))\""]
    for g,path in zip(groups,files):
        out += ['(',*['  '+repeat(r)+' || exit' for r in g],') >'+path]
    out += ['python -m checks.coordinate_report --collect '+' '.join(files),'~~~','']
    (ROOT/'COORDINATES.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--collect',action='store_true')
    a = p.parse_args()
    write(a.files,a.collect)
