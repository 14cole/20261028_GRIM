"""Timing, spin and field stability with different sizes of the BLAS pools."""
from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
from statistics import median

import numpy as np

from .large_pec import load
from .metrics import score
from .rocket_report import read


ROOT = Path('results')


def write(files):
    if not files:
        files = [ROOT/'blas_sweeps.jsonl']
    rows = sum((read(p) for p in files),[])
    first = rows[0]
    if not all(r['system']=='linux' and r['cpu']==first['cpu'] and
               r['before']['affinity']==first['before']['affinity'] and
               r['numpy']==first['numpy'] and r['scipy']==first['scipy'] for r in rows):
        raise ValueError('Separate the timings by host and library versions')
    summary = defaultdict(list)
    checks = []
    times = []
    controls = {}
    repetitions = defaultdict(set)
    for r in rows:
        g = r['ghz']
        t = r['threads']
        assert r['case']=='blas' and t in (1,2,4)
        assert r['cpu']==first['cpu'] and r['options']['threads']==4
        index = r['kind'],g,t
        if r['turn'] in repetitions[index]:
            raise ValueError('Duplicate BLAS timing')
        repetitions[index].add(r['turn'])
        d = r['details']
        x = np.ascontiguousarray(r['values'],float).view(complex)
        assert x.shape==(360,4) and np.isfinite(x).all()
        assert r['stable']==(r['kind']=='metal')
        if r['key'] not in controls:
            controls[r['key']] = load(r['key'],r['source'])
        y = controls[r['key']]
        z = score(x[:,:2],y[:,:2])
        for k in z:
            np.testing.assert_allclose(z[k],r['score'][k],rtol=2.e-9,atol=2.e-13)
        cross = abs(x[:,2:]).max()
        np.testing.assert_allclose(cross,r['peak_cross'],atol=1.e-15)
        prefix = f"{r['kind']}-{g:g} / {r['turn']} / {t}"
        checks.append(f"| {prefix} | {d['dof']:,} | {r['wall']:.3f} | {r['cpu_s']:.3f} | "
                      f"{r['peak_MiB']:.1f} | {z['worst_dB']:.5g} | {z['weak_worst_dB']:.5g} | "
                      f"{z['relative_complex_peak']:.5g} | {cross:.5g} | {d['relative_residual']:.4g} |")
        a,b = r['before'],r['after']
        assert a['affinity']==b['affinity']
        timers = d['times']
        groups = [('assembly','verification_rows'),('interpolation','reduction','expand'),
                  ('compression','early_merge'),('factor',),('solve',)]
        p = [sum(timers.get(k,0.) for k in stage) for stage in groups]
        times.append(f"| {prefix} | "+' | '.join(f'{v:.2f}' for v in p)+
                     f" | {b['system_s']-a['system_s']:.2f} | {b['process_threads']} | "
                     f"{b['voluntary']-a['voluntary']:,} | {b['preempted']-a['preempted']:,} |")
        summary[index].append(dict(wall=r['wall'],cpu=r['cpu_s'],rss=r['peak_MiB'],
                                   worst=z['worst_dB'],weak=z['weak_worst_dB'],
                                   combine=sum(p[2:])))
    text = ['# Cost of separate BLAS thread pools in full sweeps','',
            f"Linux on {first['cpu']}, four-core quota, {first['after']['affinity']} CPUs "
            f"visible to each process. NumPy {first['numpy']}, SciPy {first['scipy']}. "
            'Keep four native integration workers. Set the BLAS and OpenMP environment '
            'before a fresh process for every row. Alternate the trial order and run '
            'one timed sweep at a time. Other short tasks share the host. CPU includes '
            'all threads of the process. An idle worker waiting on another pool can '
            'consume CPU. Operating system scheduling and use of disk caching can also '
            'affect the results.','',
            'Use the 100 inch GRIM assembly rocket, 360 equatorial azimuths and all '
            'polarizations. Metal uses the current default mesh, with [the standard '
            'grid of the same size](CURRENT.md) as control. Skin uses 100 + 15j Ω, '
            'historical equal-key ordering, survey spacing, packed scratch, deferred '
            'merges and a loose factor followed by residual correction. Compare to '
            '[the dense 3 GHz or disk 4 GHz control](INVERSE.md). Both comparisons '
            'measure numerical change on the chosen mesh. Neither measures physical '
            'accuracy. Use the co-polar channels down to 40 dB below the reference '
            'peak and give the weaker maximum separately. Report the maximum absolute '
            'cross-polar amplitude. Save the complete fields in the raw records.','',
            '## Medians and worst cases','',
            'Wall, CPU and compress through solve are medians. The latter is the sum '
            'of compression, early merging, factoring and substitution timers. Speed '
            'uses the wall median with four BLAS threads as the numerator. Give peak '
            'RSS and maximum absolute dB errors across repetitions.','',
            '| Job | GHz | BLAS | Trials | Wall s | CPU s | Compress through solve s | Speed | MiB | Worst dB | Weak dB |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for (name,g,t),rs in sorted(summary.items()):
        if any(repetitions[name,g,t]!=repetitions.get((name,g,v)) for v in (1,2,4)):
            raise ValueError('Need the same trials at all three thread settings')
        base = median(r['wall'] for r in summary[name,g,4])
        wall,cpu,combine = [median(r[k] for r in rs) for k in ('wall','cpu','combine')]
        peak,worst,weak = [max(r[k] for r in rs) for k in ('rss','worst','weak')]
        text.append(f"| {name} | {g:g} | {t} | {len(rs)} | {wall:.3f} | {cpu:.3f} | "
                    f"{combine:.3f} | {base/wall:.3f} | {peak:.1f} | {worst:.4g} | {weak:.4g} |")
    text += ['','## In measurement order','',
             'The job column gives boundary and GHz, repetition, and BLAS setting. '
             'Time includes the public call with meshing and validation. ΔF is '
             'the maximum complex co-polar difference divided by the control peak. '
             'The final residual uses the solver’s own independent test rows.','',
             '| Job | Currents | Wall s | CPU s | MiB | Worst dB | Weak dB | ΔF | Cross m | Residual |',
             '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*checks,'',
             '## Selected stage timers and scheduling','',
             'Seconds per stage. Assembly includes verification rows where recorded. '
             'Reduction includes interpolation and expansion. Compression includes '
             'early merges. System CPU is included in total CPU. Threads counts all '
             'process threads present **after** the solve, including idle library '
             'workers. Switches are voluntary or involuntary counts during the call.','',
             '| Job | Assembly | Reduction | Compress | Factor | Solve | System CPU | Threads | Voluntary | Preempted |',
             '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*times,'',
             '## Reproduce from tools/FULL_WAVE','',
             '~~~bash','mkdir -p scratch']
    for filename in files:
        text += ['(']
        for r in read(filename):
            t = r['threads']
            text.append(f"  OPENBLAS_NUM_THREADS={t} OMP_NUM_THREADS={t} MKL_NUM_THREADS={t} "
                        f"python -m checks.blas_runs {r['kind']} {r['turn']} --ghz {r['ghz']:g} || exit")
        text += [f') >{filename}']
    text += ['python -m checks.blas_report '+' '.join(map(str,files)),'~~~','']
    (ROOT/'BLAS.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',type=Path)
    write(p.parse_args().files)
