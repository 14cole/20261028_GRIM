"""Summarize independent projected results and the corresponding actual runs."""
from pathlib import Path
import statistics,json,sys
base=json.load(open('cases/optyield.json'))
trials=json.load(open('cases/optyield_trials.json'))
out=[]
for n in base['budgets']:
    valid=[r for r in trials if r['n']==n and r['seed'] in base['seeds']]
    unique=correct=among=0
    peak=(-1,None)
    for r in valid:
        k=r['fail'].index(min(r['fail']))
        j=next(q for q in base['plans'] if q['name']==r['plan'])
        regret=j['rows'][k]['fail']-j['rows'][r['best']]['fail']
        unique+=k==r['best'] and r['fail'].count(min(r['fail']))==1
        correct+=k==r['best']
        among+=r['fail'][r['best']]==min(r['fail'])
        if regret>peak[0]:peak=(regret,r['plan'],r['seed'],k)
    out.append(dict(n=n,unique=unique,correct=correct,among=among,peak=peak))
print('independent forecasts',out)
history=[]
for j in base['plans']:
    file=Path('out/optyield_'+j['name']+'.log')
    lines=file.read_text().splitlines()
    assert lines[0].endswith('freddy_review_2/src/tools/FREDDY/ibc/compute.py')
    for l in lines[1:]:
        if not l.startswith('{'):continue
        v=json.loads(l)
        del v['time']
        history.append(v)
for rob in [True,False]:
    rows=[r for r in history if r['robust']==rob and r['keep']==15]
    print('actual full runs',rob,len(rows),sum(r['regret']<1e-10 for r in rows),max(x['error'] for x in rows))
    for n in base['budgets']:
        s=[r for r in rows if r['n']==n]
        if s:print(n,len(s),sum(r['regret']==0 for r in s),sum(r['regret']==0 and r['tied']==1 for r in s),max(s,key=lambda r:r['regret']))
if '--save' in sys.argv:
    Path('cases/optyield_results.json').write_text(json.dumps(dict(forecasts=out,runs=history),indent=2))
