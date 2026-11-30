from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent
out=root/'results'
rows=[]
for path in sorted(out.glob('run-*.process.json')):
    stem=path.name.split('.')[0]
    process=json.loads(path.read_text())
    original=f'run-{4 if process["order"]==8 else 1}'
    job=json.loads((out/(stem+'.json')).read_text())
    profile=json.loads((out/(stem+'.profile.json')).read_text())
    with np.load(out/(stem+'.npz')) as x, np.load(out/(original+'.npz')) as y:
        delta={p:float(np.max(abs(x[p]-y[p]))/np.max(abs(y[p]))) for p in ('TE','TM')}
    summed={key:sum(calls) for key,calls in profile.items()}
    rows.append(dict(job=stem,**process,peak_MiB=job['peak_rss_mib'],profile_s=summed,difference_from_original=delta))
(root/'summary.json').write_text(json.dumps(rows,indent=2)+'\n')
for r in rows:
    print(r['job'],r['mode'],round(r['launch_to_exit_seconds'],2),round(r['profile_s']['unaugmented_condition_svd'],2),round(r['peak_MiB']), max(r['difference_from_original'].values()))
