"""Offline randomized sensitivity conditional on the original fit and its normalization."""
import json,sys,math
import random
from pathlib import Path
from collections import Counter
root=Path(sys.argv[1])
rng=random.Random(36064)

def simulate(data,span,number,alt=None):
    c=Counter()
    cal=set(data['cal'])
    hold=set(data['hold'])
    trial=set(data['extra'])
    n=data['n']-len(hold|cal)
    variants=sorted(data['channels'])
    for _ in range(1024):
        channel=rng.choice(variants)
        blocks=data['channels'][channel]['blocks']
        found=False
        keys=sorted(blocks,key=int)
        if len(keys)<number:
            c['unavailable']+=1
            continue
        pos=set()
        for key in rng.sample(keys,number):
            a,b,width,bad=blocks[key]
            offset=rng.randrange(b-a)
            mask={a+(offset+k)%(b-a) for k in range(span)}
            pos.update(mask.intersection(bad))
            if alt and mask.intersection(alt[channel][key]).intersection(bad):found=True
        if not pos:
            c['no_violation']+=1
        elif pos&cal:c['calibration']+=1
        elif pos&hold:c['holdout']+=1
        else:
            c['escaped']+=1
            if alt:c['columns']+=int(found)
            c['probe']+=int(bool(pos&trial))
            c['uniform_expected']+=1-math.comb(n-len(pos),8)/math.comb(n,8)
            a,b=data['ranges'][data['leaf']]
            if all(x<a or x>=b for x in pos):c['outside']+=1
    assert sum(c[k] for k in ('unavailable','no_violation','calibration','holdout','escaped'))==1024
    return c

def tab(new=False):
    out={}
    rng.seed(36064)
    for f in sorted(root.glob('*-list.json')):
        label=f.name[:-10]
        if label.startswith("test")!=new:continue
        data=json.loads(f.read_text())
        if any(v['bad'] for v in data['channels'].values()):continue
        flag=None
        if len(sys.argv)>2:
            r=json.loads((Path(sys.argv[2])/(label+'.json')).read_bytes())
            assert not r['nominated']
            flag=r['flag']
        out[label]={k:simulate(data,s,m,flag) for k,s,m in
               [('one',1,1),('eight',8,1),('wide',48,1),('two_eight',8,2)]}
    return out
print(json.dumps({**tab(),**tab(True)} if len(sys.argv)>2 else tab(),sort_keys=True,indent=1))
