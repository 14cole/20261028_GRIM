"""Build report tables solely from the retained raw decisions and fields."""
from pathlib import Path
import json
import numpy as np
from fixtures import HERE
def data(p):return json.loads(p.read_text())
def load(path):
    with np.load(path/'fields.npz') as a:return {k:a[k] for k in a.files}
def err(x,y):return float(max(abs(x-y))/max(abs(y)))
root=HERE;out={'slot':[], 'ablation':[], 'complete':[], 'counts':{},'old_reference':{}}
for case in sorted((root/'scan').glob('B*/record.json')):
    name=case.parent.name[1:];d=data(case);base=root/'scan'/('N'+name);n=data(base/'record.json');rec={'GHz':d['ghz'],'published':d['published'],'measured':d['steps'][0]['change'] if d['steps'] else None,'reason':d.get('reason'),'facing_trace_max':n['slot_TE_max']}
    checks=root/'scan'/f'check_{name}_N10'; g20=root/'scan'/f'check_{name}_G20';g14=root/'scan'/f'check_{name}_G14'
    if (checks/'fields.npz').exists():
        fine=load(checks);other=load(root/'scan'/f'check_{name}_N8');rec['fine_facing_trace_max']=data(checks/'record.json')['slot_TE_max'];rec['N_drift']={p:err(other[p],fine[p]) for p in ['TE','TM']}
        if (g20/'fields.npz').exists():
            f=load(g20); r=load(g14)
            if 'TE' in f and 'TE' in r:
                rec['reference_uncertainty']=max(max(err(f[p],fine[p]),err(f[p],r[p]),rec['N_drift'][p]) for p in ['TE','TM'])
                if d['published']:rec['error']={p:err(load(case.parent)[p],fine[p]) for p in ['TE','TM']}
    out['slot'].append(rec)
ref=load(root/'references/twin_0.3_4_N13');
for case in sorted((root/'ablate').glob('*/record.json')):
    d=data(case);z=load(case.parent);steps=d['steps'];out['ablation'].append(dict(set=case.parent.name,panels=steps[0]['panels'],change=steps[0]['change'],published=d['published'],candidate_error={p:err(z['0_fine_'+p],ref[p]) for p in ['TE','TM']}))
for p in sorted((root/'replay').glob('*/host.json')):out['complete'].append(dict(case=p.parent.name,**data(p)))
for p in data(root/'summary.json')['jobs']:
    key=p['job'].split('_')[0]+'/'+str(p['target']);z=out['counts'].setdefault(key,dict(attempts=0,published=0,refused=0,qualified_wrong=0,uncertain_published=0));z['attempts']+=1;z['published']+=int(p['published']);z['refused']+=int(not p['published']);z['qualified_wrong']+=int(p.get('reference_admissible') and p['published'] and not p['in_target'] or 0);z['uncertain_published']+=int(p['published'] and not p.get('reference_admissible'))
with np.load(root/'claude-twin-reference.npz') as claude:out['old_reference']={p:err(claude['ref_'+p],ref[p]) for p in ['TE','TM']}
print(json.dumps(out,indent=1))
