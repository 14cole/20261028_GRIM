"""Compare the fine quadrature at two, four and eight lanes on one CPU."""
from pathlib import Path
from statistics import median

from .rocket_report import read


def tables(out,prefix,suffixes,description,commands):
    for suffix in suffixes:
        filename = f'results/six_{prefix}{suffix}.jsonl'
        if not Path(filename).exists():
            continue
        samples = read(filename)
        real = prefix=='real'
        r = samples[0]
        ghz = r['ghz' if real else 'mesh_ghz']
        free = 'solo' in suffix
        status = 'without a competing solver' if free else 'during a larger solve'
        print(f"\n## {description} at {ghz:g} GHz {status}\n",file=out)
        print(f"{r['system'].capitalize()} x64, {r['cpu']}, {r['threads']} BLAS thread, "
              f"{r['native_threads']} native thread.\n",file=out)
        print('| Operator | Rows | Width | Lanes | Repeats | Wall s | CPU s | High MiB | CPU ratio | '
              'Frobenius | Entry / peak |',file=out)
        print('|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',file=out)
        stages = sorted(set(u['lanes' if real else 'stage'] for u in samples))
        kinds = list(dict.fromkeys(u['kind'] for u in samples))
        for kind in kinds:
            for s in stages:
                cells = [u for u in samples if u['kind']==kind and u['lanes' if real else 'stage']==s]
                assert all(u['high'] and u['threads']==u['native_threads']==1 for u in cells)
                a = cells[0]
                t = median(u['process_s'] for u in cells)
                if s==stages[0]:
                    base = t
                lanes = s if real else {2:2,3:2,4:4,5:8}[s]
                w = median(u['assembly_s'] for u in cells)
                peak = max(u['peak_MiB'] for u in cells)
                err = max(u['relative_frobenius'] for u in cells)
                entry = max(u['relative_peak'] for u in cells)
                print(f"| {kind} | {a['rows']} | {a['dof']:,} | {lanes} | {len(cells)} | "
                      f"{w:.5f} | {t:.5f} | {peak:.1f} | {base/t:.3f}× | {err:.3g} | {entry:.3g} |",
                      file=out)
        prio = '' if free else 'nice -n 15 '
        module = 'wide' if real else 'kernel_pair'
        size = f"--rows {r['rows']}" if real else f"--count {r['rows']//2}"
        options = '--kinds '+' '.join(kinds) if real else '--stages '+' '.join(map(str,stages))
        commands.append(prio+f'python -m checks.{module} --high --ghz {ghz:g} {size} '
                        f'--repeats {len(cells)} {options} >{filename}')


def main():
    commands = []
    with Path('results/SIX.md').open('w',encoding='utf8') as out:
        print("""# Fine quadrature on x64

Use the same mesh, six-point rule on each far triangle and double precision for
each comparison. The controls evaluate one abscissa at a time. The two-lane
path pairs abscissae. The wider routines process several source panels together.
The tests include the ordinary treatment of close panels, reduction to the
current basis and mixed groups falling back to portable code. Air, coating
and absorber use the two-current problem in [DAMPED.md](DAMPED.md). The
first two-lane test of those three media uses the original near rows. Stage
3 also uses the affine row transformation for the near part. Both agree
with the scalar control to roundoff.

Times are medians for assembly with the order reversed between repetitions.
Compare processor time to the two-lane time. Peak process memory includes
the scalar matrix and preceding comparisons in that process. Frobenius gives
the largest relative matrix norm change in the strip across repetitions.
Entry gives the largest absolute change divided by the peak magnitude.
The shared runs used reduced priority while the 10 GHz impedance run
was active under a four-core quota. Expect delays and cache interference.""",file=out)
        for prefix,description in [('real','Lossless strips'),('lossy','Two-current strips')]:
            tables(out,prefix,('','3','_solo','3_solo'),description,commands)
        if Path('results/six_lossy3_solo.jsonl').is_file():
            print("""
In isolation, eight lanes beat the paired path in the median CPU time
for every combination here. Four lanes were slightly faster for the
small electric-only and absorber strips, and on the larger coating
strip. The fastest width therefore depends on the block and workload.
These timings cover one processor model.""",file=out)
        print("""
Use the widest supported routine for distant panels on this rule. The small
concurrent trials gave mixed results. All widths use the same rule and the
same treatment of near pairs. The tests measure implementation error.
Physical accuracy also depends on the geometry and current discretization.
See the [compatibility checks](PORTABLE.md) for the fallback.

## Reproduce in tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1""",file=out)
        print(*commands,sep='\n',file=out)
        print("""python -m checks.six_report
python -m unittest checks.test_wide checks.test_material_kernel checks.test_dual checks.test_near
```""",file=out)


if __name__=='__main__':
    main()
