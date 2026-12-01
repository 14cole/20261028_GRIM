"""Score numeric arrays directly; compare every channel of every uninstrumented run."""
import json
import statistics
from pathlib import Path
import numpy as np

d=Path(__file__).resolve().parent/'results'
out={}
for fixture in ('airfoil','strip'):
    runs={mode:[json.loads((d/f'{fixture}-{mode}-{i}.summary.json').read_text()) for i in (1,2,3)] for mode in ('base','trial')}
    fields={mode:[dict(np.load(d/f'{fixture}-{mode}-{i}.npz')) for i in (1,2,3)] for mode in runs}
    ref=fields['base'][0]
    errors={mode:{p: max(float(np.max(abs(x[p]-ref[p]))/np.max(abs(ref[p]))) for x in ff) for p in ('TE','TM')} for mode,ff in fields.items()}
    assert all(np.array_equal(ref['angles'],x['angles']) for ff in fields.values() for x in ff)
    assert max(errors['trial'].values())<=1e-9 and max(errors['base'].values())<=1e-9
    assert all(row['ok'] for rr in runs.values() for row in rr)
    keys=('wall_seconds','cpu_seconds','rss_mib')
    data={mode:{k:[r[k] for r in rr] for k in keys} for mode,rr in runs.items()}
    medians={mode:{k:statistics.median(v) for k,v in rec.items()} for mode,rec in data.items()}
    pct={k:100*(medians['trial'][k]/medians['base'][k]-1) for k in keys}
    prof={mode:json.loads((d/f'{fixture}-{mode}-profile.summary.json').read_text()) for mode in runs}
    out[fixture]=dict(all_pass=True,raw=data,median=medians,trial_change_percent=pct,max_field_error=errors,profile=prof)
extra_files = [d/f'strip-{mode}-{i}.summary.json' for mode in ('base','trial') for i in (4,5)]
if all(p.exists() for p in extra_files):
    ref=dict(np.load(d/'strip-base-1.npz'))
    all_strip={}
    for mode in ('base','trial'):
        rr=[json.loads((d/f'strip-{mode}-{i}.summary.json').read_text()) for i in (1,2,3,4,5)]
        assert all(r['ok'] for r in rr)
        qq=[dict(np.load(d/f'strip-{mode}-{i}.npz')) for i in (1,2,3,4,5)]
        assert all(np.array_equal(ref['angles'],u['angles']) for u in qq)
        errs={k:max(float(np.max(abs(u[k]-ref[k]))/np.max(abs(ref[k]))) for u in qq) for k in ('TE','TM')}
        assert max(errs.values())<1e-9
        values={k:[r[k] for r in rr] for k in ('wall_seconds','cpu_seconds','rss_mib')}
        all_strip[mode]={'raw':values,'median':{k:statistics.median(w) for k,w in values.items()},'max_field_error':errs}
    out['strip_five_runs']=all_strip
for p in sorted(d.glob('far-*.summary.json')):
    j=json.loads(p.read_text())
    if 'far_budget' in j: out[p.stem]=j
(d/'score.json').write_text(json.dumps(out,indent=2))
print(json.dumps({f:{k:r[k] for k in ['median','trial_change_percent','max_field_error']} for f,r in out.items() if 'median' in r},indent=2))
