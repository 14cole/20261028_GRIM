"""Generate the literal test geometries from the two pinned Claude fixture sources."""
import json, os, sys
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'upstream'))
import fx

cases=[]
for name,layers,ratio,target in [
 ('junction',0,.5,1e-4),('junction',3,.3,1e-4),('junction',3,.5,1e-4),('junction',12,.5,1e-4),('junction',8,.3,1e-4),
 ('coated_tri',0,.5,1e-3),('coated_tri',3,.5,1e-3),('coated_tri',1,.3,1e-3),('coated_tri',2,.3,1e-3),('coated_tri',1,.7,1e-3),('coated_tri',2,.7,1e-3),('coated_tri',3,.7,1e-3),('coated_tri',4,.7,1e-3),('coated_tri',6,.7,1e-3),
 ('gap',0,.5,1e-4),('gap',3,.3,1e-4),('gap',0,.5,1e-3),('gap',4,.5,1e-3),('gap',8,.5,1e-3),
 ('notch',0,.5,1e-3),('notch',3,.3,1e-3),('notch',6,.7,1e-3),
 ('mixed15',0,.5,1e-3),('mixed15',4,.5,1e-3),('mixed15',8,.5,1e-3),('mixed15',8,.7,1e-3),('mixed15',16,.5,1e-3),('mixed15',12,.3,1e-3),
 ('mixed2',0,.5,1e-3),('mixed2',8,.5,1e-3),('mixed15',0,.5,1e-4),('mixed15',8,.5,1e-4)]:
    cases.append((name,layers,ratio,target))
# Also retain all unique settings from Claude's broad screen, where a complete native baseline comparison exists.
for f in ['sweep_grading.jsonl','sweep_grading_patched.jsonl']:
    for line in (root/'upstream'/f).read_text().splitlines():
        r=json.loads(line)
        if 'target' not in r:continue
        row=(r['fixture'],r['layers'],r['ratio'] if r['layers'] else .5,r['target'])
        if row not in cases:cases.append(row)
items=[]
for name,n,q,t in cases:
    stem=f'{name}_L{n}_q{q:g}'; key=f'{stem}_t{t:g}'; geo=root/'fixtures'/(stem+'.geo')
    if name=='mixed2':
        text=fx.mixed.text(scale=2,layers=n,ratio=q);freq=15
    else:
        text=fx.text(name,layers=n,ratio=q);freq=fx.FIXTURES[name][0]
    geo.write_text(text)
    u={'gap':dict(TE=1.9e-6,TM=3.8e-6),'mixed15':dict(TE=1.3e-5,TM=2.8e-6),'mixed2':dict(TE=2.8e-5,TM=1.0e-5)}.get(name)
    if not u:u=json.loads((root/'refs'/f'{name}.json').read_text())['uncertainty']
    items.append(dict(key=key,geo=geo.name,fixture=name,frequency=freq,layers=n,ratio=q,target=t,reference_uncertainty=u))
(root/'cases.json').write_text(json.dumps(items,indent=1)+'\n');print(len(items))
