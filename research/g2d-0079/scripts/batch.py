"""batch.py WORK LANES: run every solve and split in fresh processes, resumable. Writes only to WORK."""
import json,sys,os,subprocess,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
W=Path(sys.argv[1]);lanes=int(sys.argv[2]);here=Path(__file__).parent;cases=here.parent/'cases'
for d in('fields','split','rows'):(W/d).mkdir(parents=True,exist_ok=True)
specs=[json.load(open(p)) for p in sorted(cases.glob('*.json'))];jobs=[];py=sys.executable
solvable=[s for s in specs if s['group'] not in('tuning','operator only','duet20')]
order=dict(low=0,resonance=1,series=2,sharp=3,fixture=4,null=3,repeat=3,large=5)
for s in sorted(solvable,key=lambda s:order[s['group']]):
    for arm in('dense','fmm','compressed'):
        o=W/'fields'/f"{s['name']}-{arm}";c=[py,here/'solve.py',cases/(s['name']+'.json'),arm,o]
        jobs.append((o,c,s['group']=='large'))
sweep={'trio_60','res_b','low_trio_0.01','low_solo_0.001'}
for s in sorted(solvable,key=lambda s:order[s['group']]):
    if s['name'] in('trio_10ghz','loss2000') or s['group'] in('fixture','null','repeat'):continue
    o=W/'split'/s['name'];t=['1e-12:150','1e-12:40']+(['1e-6:40','1e-8:40','1e-10:40','1e-14:40'] if s['name'] in sweep else [])
    jobs.append((o,[py,here/'dissect.py',cases/(s['name']+'.json'),o]+t,False))
def go(j):
    o,c,big=j;run(o,c)
    if o.parent.name=='fields' and o.with_name(o.name+'.json').exists() and json.load(open(str(o)+'.json'))['status']!='accepted':
        q=o.with_name(o.name+'-gate_off');run(q,c[:-1]+[q,'strict=0'])
def run(o,c):
    if Path(str(o)+'.json').exists():return
    t=time.time()
    with open(str(o)+'.log','w') as f:
        try:r=subprocess.run(list(map(str,c)),stdout=f,stderr=f,timeout=2400).returncode
        except subprocess.TimeoutExpired:r='timeout'
    with open(W/'batch.log','a') as f:f.write(f'{o.parent.name}/{o.name} rc={r} {time.time()-t:.0f}s\n')
small=[j for j in jobs if not j[2]];big=[j for j in jobs if j[2]]
with ThreadPoolExecutor(lanes) as ex:list(ex.map(go,small))
for j in big:go(j)
