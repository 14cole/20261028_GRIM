"""Check the 10 GHz preflight against two recorded memory transitions."""
from pathlib import Path
import json
from .rocket_report import read

ROOT = Path('results')


def write():
    first = read(ROOT/'pilot10_stage.jsonl')
    replay = read(ROOT/'budget_replay.jsonl')
    host, = {(r['system'],r['cpu'],r['threads']) for r in first+replay}
    assert len(first)==len(replay)==2
    names = ['Impedance','PEC']
    out = ['# A changing memory budget at 10 GHz','',
           f'{host[0].capitalize()} x64 on {host[1]}, four-core quota and {host[2]} threads. '
           'Two 360-azimuth plans for the 100 inch GRIM rocket. Each call meshed the body '
           'and prepared the solver without assembling the current matrix or solving for '
           'the fields. There is no angular error for a plan. Timings include geometry '
           'work. Peak is process high water during planning. GB is decimal.','',
           'In the [initial records](pilot10_stage.jsonl) the displayed budget came from '
           'before meshing. The work arrays were bounded using a fresh reading after '
           'meshing. With rising available memory, the estimated use could exceed the '
           'displayed limit. With falling available memory, comparing the estimates to '
           'the older limit could miss a shortage. Read the memory ceiling before and '
           'after meshing and use the smaller value throughout the plan.','',
           'The [replay](budget_replay.jsonl) supplies the original readings in their '
           'original order, then checks equality of the displayed and operational limits. '
           'This exercises both directions without trying to reproduce other processes '
           'or the state of the file cache. A new solver job will check free resources '
           'again. The retained ranks and solver memory are estimates until the run.','',
           '| Plan | Currents | Before GB | After GB | Old estimate GB | New limit GB | New estimate GB | Minimum RAM GB | Scratch cap GB | Uncapped GB |',
           '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for i,(r,t) in enumerate(zip(first,replay)):
        o, = r['plans']
        p = t['details']
        h = p['hierarchy']
        limit = min(t['pre'],t['post'])
        assert t['source']==i and r['case']=='plan' and t['case']=='guard'
        assert t['pre']==o['budget_bytes']
        assert t['post']==o['hierarchy']['allocate']+o['hierarchy']['reserve']
        assert p['dof']==o['dof'] and p['budget_bytes']==h['allocate']+h['reserve']+p.get('sweep_bytes',0)==limit
        assert p['estimated_bytes']<=limit
        vals = (t['pre'],t['post'],o['estimated_bytes'],limit,p['estimated_bytes'],
                h['minimum_with_disk']+p.get('sweep_bytes',0),p['estimated_disk_bytes'],h['forecast_disk'])
        out.append(f"| {names[i]} | {p['dof']:,} | "+' | '.join(f'{v/1.e9:.6f}' for v in vals)+' |')
    out += ['','The minimum assumes that completed factors can move to disk. A dense '
            'fallback, a larger rank or a full disk can still stop the job. The time '
            'forecast is for a complete simulation and is distinct from the measured '
            'cost of the plan.','',
            '| Plan | First s | First MiB | Replay s | Replay MiB | Forecast s |',
            '|:---|---:|---:|---:|---:|---:|']
    for key,r,t in zip(names,first,replay):
        out.append(f"| {key} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | "
                   f"{t['seconds']:.2f} | {t['peak_MiB']:.1f} | {t['details']['estimated_seconds']:.2f} |")
    out += ['','## Alerts during replay','']
    for key,r in zip(names,replay):
        out.extend(f"* {key}. {s}" for s in r['details']['alerts'])
    out += ['','## Reproduce','',
            'The first two commands request fresh plans and use live readings. The next '
            'commands use the archived pressure transitions. Run in tools/FULL_WAVE. '
            'To rescore from the records use only the last command.','',
            '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for mode,r in zip(['legacy_measure','measure'],first):
        opts = json.dumps(r['options'],separators=(',',':'))
        props = json.dumps(r['model'],separators=(',',':'))
        out.append(f"python -m checks.{mode} rocket 10 --plan --options '{opts}' --model '{props}'")
    out += ['(for i in 0 1; do python -m checks.budget_replay "$i" || exit; done) >results/budget_replay.jsonl',
            'python -m checks.budget_report','~~~','']
    (ROOT/'BUDGET.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    write()
