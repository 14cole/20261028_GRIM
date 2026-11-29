"""Summarize paired stage timings plus every complex field and current column."""
import argparse
import json
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('scratch_prefix',help='For example /tmp/ghost-lustudy-')
args=p.parse_args()
here=Path(__file__).resolve().parent
runs=('direct1','anchor1','anchor2','direct2','production')
data={name:json.loads((here/name/'stats.json').read_text()) for name in runs}
freqs=data['direct1']['frequencies_GHz']
def median_values(names,method):
    vals=[method(data[name]) for name in names]
    return float(np.median(vals))
def per_frequency(run,f):
    row=next(row for row in run['rows'] if row['GHz']==f)
    stages=[r for r in run['stages'] if r['GHz']==f]
    result={key:sum(s[key] for s in stages) for key in ('assembly','lu','triangular','validate','corrections','triangular_calls')}
    result.update(wall=row['wall'],linear=result['lu']+result['triangular']+result['validate'],
                  fallback=sum(s['fallback'] for s in stages))
    return result
modes={'direct':['direct1','direct2'],'anchor':['anchor1','anchor2']}
out={'per_frequency':{},'run':{},'comparisons':{}}
for f in freqs:
    dest={}
    for method,names in modes.items():
        all_rows=[per_frequency(data[n],f) for n in names]
        dest[method]={k:float(np.median([v[k] for v in all_rows])) for k in all_rows[0]}
    out['per_frequency'][f]=dest
for run,d in data.items():
    out['run'][run]=dict(wall=d['geometry_time']+sum(r['wall'] for r in d['rows']),cpu=sum(r['cpu'] for r in d['rows']),peak_MiB=max(r['peak_MiB'] for r in d['rows']),retained_MiB=d['retained_anchor_bytes']/2**20)
    assert len({s['mesh'] for s in d['stages']})==1
column_comparisons={}
for ref,trial in (('direct1','anchor1'),('direct1','direct2'),('anchor1','anchor2'),('production','direct1'),('production','anchor1')):
    Name=f'{ref}_vs_{trial}'
    fr=np.load(here/ref/'fields.npz')
    ft=np.load(here/trial/'fields.npz')
    fields=[]
    current=[]
    for k in fr.files:
        scale=np.max(np.abs(fr[k]))
        diff=np.abs(ft[k]-fr[k])
        eps=np.finfo(float).tiny
        err=diff/max(scale,eps)
        column_comparisons[f'{Name}_{k}_field_absolute']=diff
        column_comparisons[f'{Name}_{k}_field_peak']=err
        fields.append(dict(name=k,abs=float(np.max(diff)),peak=float(np.max(err)),
                           per_angle=float(np.max(diff/np.maximum(np.abs(fr[k]),eps))),
                           angular_l2=float(np.linalg.norm(diff)/max(np.linalg.norm(fr[k]),eps))))
    for name in sorted(Path(args.scratch_prefix+ref).glob('*.npy')):
        r=np.load(name)
        t=np.load(Path(args.scratch_prefix+trial)/name.name)
        e=np.linalg.norm(r-t,axis=0)/np.maximum(np.linalg.norm(r,axis=0),np.finfo(float).tiny)
        column_comparisons[f'{Name}_{name.stem}_current_relative']=e
        current.append(dict(name=name.stem, max_relative=float(np.max(e))))
    assert len(fields)==10 and len(current)==10
    out['comparisons'][Name]={'fields':fields,'currents':current,
        'worst_field_peak':max(p['peak'] for p in fields),
        'worst_field_individual':max(p['per_angle'] for p in fields),
        'worst_current_column_l2':max(p['max_relative'] for p in current)}
np.savez_compressed(here/'all_column_comparisons.npz',**column_comparisons)
(here/'summary.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps(out['run'],indent=2))
for f,rows in out['per_frequency'].items():
    print(f, [(method,*(round(row[k],3) for k in ('wall','assembly','lu','triangular','validate','linear','corrections','fallback'))) for method,row in rows.items()])
for name,row in out['comparisons'].items():
    print(name, *(row[k] for k in ('worst_field_peak','worst_field_individual','worst_current_column_l2')))
