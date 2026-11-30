"""Recompute conclusions from Claude's archived rows without running his Automatic study."""
import json,argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('study',type=Path);a=p.parse_args()
def load(name):
    target=a.study/'results'/name
    if not target.exists():target=a.study/('results_'+name.replace('/','_'))
    return json.loads(target.read_text())
r=load('resonance/rows.json')+load('outer/rows.json')
width=load('width.json'); jobs=load('jobs_summary.json')
out={'rows':len(r),'thresholds':{},'detuning_products':[]}
for t in [1e-3,1e-4]:
    counts=dict(both_pass=0,field_only_fails=0,probe_only_fails=0,both_fail=0)
    for v in r:
        bad=v['field_error']>t
        alert=v['validation_worst']>t
        key=[['both_pass','probe_only_fails'],['field_only_fails','both_fail']][int(bad)][int(alert)]
        counts[key]+=1
    out['thresholds'][t]=counts
for v in width:
    delta=v['relative_offset']
    if v['material']=='cavity' and delta in (1e-8,1e-7,1e-6):
        out['detuning_products'].append({'mode':v['mode'],'offset':delta,'TE':v['TE']*delta,'TM':v['TM']*delta})
tight={i['method']:i for i in jobs if i['ghz']==15 and i['target']==1e-4}
u=tight['ghost_ladder'];g=tight['hp_ladder']
out['reported_wedge']={'uniform':u,'graded':g,'wall_ratio':u['wall_s']/g['wall_s'],'rss_ratio':u['peak_rss_mib']/g['peak_rss_mib'],'uniform_gib':u['peak_rss_mib']/1024,'error_ratios':{pol:u['error'][pol]/g['error'][pol] for pol in ['TE','TM']}}
out['min_fitted_among_nodal_failures']=min((i for i in r if i['route']=='nodal' and i['field_error']>1),key=lambda v:v['fitted_probe_residual'])
print(json.dumps(out,indent=2))
