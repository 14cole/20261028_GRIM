"""Reproduce the storage pilot table from the three fresh processes."""
import json
from pathlib import Path


def main():
    runs = list(map(json.loads,Path('results/early_merge.jsonl').read_text().splitlines()))
    assert len({(r['cpu'],r['system'],r['threads'],r['ghz'],r['dof'],r['leaf'],
                 tuple(r['support']),r['sector'],r['strip_bytes']) for r in runs})==1
    f = runs[0]
    lines = ['# When to merge the row strips', '',
             f"Linux x64, {f['cpu']}, {f['threads']} thread, concurrent with the large sweep. "
             f"Use the loaded airframe at {f['ghz']:g} GHz, {f['dof']} currents, "
             f"leaf limit {f['leaf']}. Directly integrate the upper corner "
             f"of the largest symmetry block ({f['support'][0]} by {f['support'][1]}). "
             "Compare the compressed representation to every original entry in double precision. "
             "Wall time before scoring includes meshing, physical integration, projection, storage "
             "and merging. Merge time counts range finding and recombination, excluding final writes. "
             "Process peak includes checks. Temporary file sizes exclude the test reference file.",
             '',
             '| Method | Wall s | Merge s | Peak MiB | Peak file MB | Retained MB | Merge workspace MB | Relative Frobenius |',
             '|:---|---:|---:|---:|---:|---:|---:|---:|']
    for r in runs:
        lines.append(f"| {r['mode']} | {r['total_before_check_s']:.2f} | {r['join_s']:.3f} | "
                     f"{r['peak_MiB']:.1f} | {r['peak_bytes']/1e6:.2f} | {r['final_bytes']/1e6:.2f} "
                     f"| {r['managed_work']/1e6:.2f} | {r['relative']:.4g} |")
    lines.extend(['',
        'Individual retains the original compressed leaves. Whole combines after the entire '
        'upper corner is ready. Quarter also combines each quarter of the corner as soon as '
        'it is available. A complete merge leaves more room for the next corner on the same '
        'disk. Intermediate merges save some peak disk and working space within this one corner '
        'at a cost in compression time. These are local tests of storage and matrix error.',
        '', '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'for mode in whole quarter individual; do',
        '  nice -n 12 python -m checks.early_merge "$mode" --ghz 2 --leaf 480',
        'done > results/early_merge.jsonl',
        'python -m checks.early_report','```',''])
    Path('results/EARLY.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    main()
