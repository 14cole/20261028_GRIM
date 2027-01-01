"""Rebuild the restart comparison from one JSON record per fresh process."""
from pathlib import Path

from .restart import STAGES
from .rocket_report import read


def write():
    folder = Path('results')
    rows = read(folder/'restart.jsonl')
    assert tuple(r['stage'] for r in rows)==STAGES
    assert [r['code'] for r in rows]==[0,130,0,0,0,2]
    assert all(r['system']=='linux' and r['threads']==4 for r in rows)
    cpu, = {r['cpu'] for r in rows}
    n,e,f,p = rows[0]['shape']
    assert (n,e,f,p)==(360,3,33,4)
    stop = rows[1]
    lines = ['# Resuming verification after a stop','',
        f'Run the [sheet example](../examples/band.json) on {n} azimuths, '
        f'{e} elevations, {f} frequencies across the same interval and {p} channels. '
        'Choose survey resolution, a shared band mesh and `verify=true`. Solve '
        'each requested frequency and angle directly. Use a fresh process per step. '
        'The control is a complete run without checkpoints. The question is whether '
        'the two grids and their differences survive cancellation and resumption. '
        'There is no independent physical reference.','',
        f'Linux x64 on {cpu}, four-core quota, four native and BLAS workers. '
        'Report elapsed time inside the CLI, including the final write and all '
        'checkpoint I/O. MiB is peak process RSS including GRIM loading and '
        'comparison. Cache bytes count the complete files in the resume directory. '
        'No matrix factors are stored there.','',
        '| Step | Exit | s | MiB | Saved | Reused | Cache bytes | New meshes | ΔF / peak | Δ refinement, m | Δ signed change, dB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        suffix = '– | – | – | –'
        if r['code']==0:
            assert r['shape']==rows[0]['shape']
            suffix = (f"{r['meshes']} | {r['peak_relative']:.4g} | "
                      f"{r['delta_m']:.4g} | {r['db_max']:.4g}")
        lines.append(f"| {r['stage']} | {r['code']} | {r['cli_s']:.3f} | {r['peak_MiB']:.1f} | "
                     f"{r['saved']} | {r['reused']} | {r['bytes']:,} | {suffix} |")
    grid = rows[0]
    gap = grid['direct_change']
    lines += ['',
        f"All {grid['samples']:,} complex samples in each completed output were loaded "
        'through `RcsGrid.load`. Check the axes, polarization order, raw field, '
        'power, phase and amplitude conventions. Compare the complete complex field '
        'with the direct run, relative to the control peak at each frequency. Also '
        'report the maximum absolute differences in the two saved refinement arrays. '
        'In addition require exact agreement of all three arrays on the full cache '
        'hit with the previous partially regenerated result.','',
        f"The direct comparison of the two mesh resolutions themselves gives "
        f"{gap['worst_dB']:.4g} dB worst through the 40 dB floor and "
        f"{gap['weak_worst_dB']:.4g} dB among weaker looks above 10⁻¹² times "
        f"the frequency peak. The largest apparent leakage below that is {gap['leak_m']:.4g} m. "
        f"The largest returned relative residual is {grid['worst_residual']:.4g}.",'',
        f"After {stop['saved']} completed checkpoints, request cancellation by "
        'creating the stop file at the fine-grid preflight of the next frequency. '
        f"The CLI returned after {stop['stop_s']:.5f} s. This one observation does "
        'not bound cancellation inside a factorization. Check that the old output '
        'is unchanged and there are no partial files. Restart, then move the files '
        'at indices 0, 4, 5, 7, 10 and the final index aside and repeat. After '
        'loading the fully populated set, put the complete file for index 2 in '
        'place of index 3. Require a refusal and preservation of the previous '
        'output. The test uses a private temporary directory.','',
        '## Repeat from tools/FULL_WAVE','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'python -m checks.restart >results/restart.jsonl',
        'python -m checks.restart_report',
        'python -m unittest checks.long.Long.test_cli_restart','~~~','',
        'The last command uses a smaller job as a regression test on both OS targets. '
        'See the [individual records](restart.jsonl) for versions and per-step checks.','']
    (folder/'RESTART.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    write()
