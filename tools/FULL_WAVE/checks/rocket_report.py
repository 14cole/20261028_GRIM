"""Produce the per-frequency table and a list of all threshold misses."""
from pathlib import Path
import json
import csv
import sys


def read(path):
    return [json.loads(v) for v in Path(path).read_text().splitlines()]


def main(files):
    previous = read('results/rocket_agreement.jsonl')
    ref = read('results/rocket_reference.jsonl')
    basic = {row['ghz']:row for row in previous if row['case']=='baseline'}
    survey = [row for row in previous if Path(row['fields']).name in
              ('projected-rocket-1.5.npy','mixed-rocket-3.npy','hr1e-05-1280-auto-rocket-4.npy')]
    series = [('Baseline',list(basic.values())),('Survey',survey)]
    for f in files:
        data = read(f)
        label = Path(f).stem.split('_agreement')[0].replace('_',' ').capitalize()
        series.append((label,data))
    if len({(r['cpu'],r['threads'],r['system']) for _,rows in series for r in rows})!=1:
        raise ValueError("Compare timings on one platform with a common thread count")
    sample = ref[0]
    report = Path('results/ROCKET.md')
    with report.open('w',encoding='utf-8') as out,Path('results/rocket_misses.csv').open('w',newline='') as csvfile:
        w = csv.writer(csvfile,lineterminator='\n')
        w.writerow(['solver','GHz','az_deg','channel','test_minus_finer_dB','below_minus40'])
        def line(text=''):
            print(text,file=out)
        line('# Common finned-body comparison')
        line()
        line('Linux x64, '+sample['cpu']+', '+str(sample['threads'])+' threads, 360 azimuths, zero elevation. '
             'The GRIM assembly rocket is scaled to 100 inches. These are measured end-to-end solver times '
             'and process high-water marks. Each solve has its own process. Some early timings overlapped '
             'short tests and builds. See LOG.md for provenance.')
        line()
        line('**These errors measure agreement with a finer full-wave mesh.** No exact or measured field '
             'is available for this rocket. Similar errors can persist on both meshes. Count each VV and HH '
             'sample separately. The floor is 40 dB below the joint peak of the finer mesh at that frequency. '
             'The [miss list](rocket_misses.csv) includes every magnitude difference over 3 dB, even below the floor.')
        line()
        line('| GHz | Solve | Currents | s | MiB | Speedup | Through floor | Within 1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak worst dB | Max complex / peak |')
        line('|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
        for g in sorted(basic):
            for name,rows in series:
                for r in rows:
                    if r['ghz']!=g:
                        continue
                    speed = basic[g]['seconds']/r['seconds']
                    line(f"| {g:g} | {name} | {r['dof']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {speed:.2f}× | "
                         f"{r['above_floor']} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | {r['worst_dB']:.3f} | "
                         f"{r['looks']-r['above_floor']} | {r['weak_over_3dB']} | {r['weak_worst_dB']:.3f} | "
                         f"{r['relative_complex_peak']:.4g} |")
                    for az,ch,d,weak in r['misses']:
                        w.writerow([name,g,az,ch,f'{d:.6f}',int(weak)])
        line()
        line('## Common finer meshes')
        line()
        line('The comparison used spacing 0.132, grading 0.55, fine quadrature and hierarchical '
             'tolerance 5e−6. The last column is a signed projection test of the linear residual. '
             'The absolute scattering error of the reference itself is unknown.')
        line()
        line('| GHz | Currents | s | MiB | Projected residual |')
        line('|---:|---:|---:|---:|---:|')
        for row in ref:
            info = row['details']
            line(f"| {row['ghz']:g} | {info['dof']} | {row['seconds']:.2f} | {row['peak_MiB']:.1f} | "
                 f"{info['relative_residual']:.4g} |")
        line()
        line('Survey is the early dense orbit-reduced run at 1.5 GHz, mixed dense run at 3 GHz '
             'and streamed hierarchical run at 4 GHz. Those development stages used the same survey '
             'profile. The baseline is the other branch pinned in checks/baseline.py. Standard is the '
             'same public default on all three frequencies at commit 4e6a365.')
        line()
        line('See [the finer control experiment](EDGES.md) before interpreting the 1.5 GHz '
             'results. Two HH returns that were weak here rose into the scored band. '
             'The standard mesh missed each by over 4 dB against that control.')
        line()
        line('Regenerate the table from stored scores with')
        line()
        line('```text')
        line('python -m checks.rocket_report '+' '.join(files))
        line('```')


if __name__=='__main__':
    main(sys.argv[1:] or ['results/standard_agreement.jsonl'])
