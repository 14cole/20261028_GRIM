"""Additional consistency checks and timing statistics on Linux results."""
import csv,json,sys,hashlib
from statistics import median
from pathlib import Path
import numpy as np
from shapes import CASES
from collections import defaultdict
root,out=map(Path,sys.argv[1:3])
def read(p):return json.loads(p.read_bytes())
def table(name,rows):
    with (out/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def rows(name):
    with (out/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def stats(p):
    d=read(p)
    st=d['stages']
    assert d['quality'] and d['backend']=='cpu'
    return dict(wall=float(p.with_suffix('.wall').read_text()),solver=d['seconds'],rss=d['peak'],assembly=st.get('operators',0),factor=st['factorization'])
a=rows('audits')
assert len(rows('physics'))==24 and len(rows('nulls'))==12 and len(rows('series'))==15
assert len(rows('timing'))==96 and len(rows('incremental-raw'))==48
assert len(rows('scaling'))==4
outcomes=[]; maxima=[]
for label,keys,arms in [('raw',28,['stock','near','far','both']),('auto',8,['stock','both']),('seed1',3,['stock','both']),('seed2',3,['stock','both'])]:
    for arm in arms:
        part=[r for r in a if r['run']==label and r['arm']==arm]
        assert len(set(r['case'] for r in part))==len(part)==keys
        for row in part:
            p=root/label/row['case']
            ref=read(p/'ref.json')
            data=read(p/(arm+'.json'))
            assert ref['mesh']==data['mesh'] and ref['scene']==data['scene'] and data['quality']
            assert len(data['batches'])==4 and sum(b['shape'][1] for b in data['batches'])==722
            for i,t in enumerate(ref['batches']):
                b=data['batches'][i]
                assert b['b']==t['b'] and t['shape']==b['shape']
                err=t['audit'][arm]
                outcomes.append(dict(run=label,case=row['case'],arm=arm,batch=i,columns=t['shape'][1],rhs_sha256=b['b'],x_sha256=b['x'],dense_x_sha256=t['x'],
                     physical=err[0],eq=err[1],physical_misses=err[2],eq_misses=err[3]))
        for name,group in [(label,part)]+([('primary',[r for r in part if r['case'] in CASES])] if label=='raw' else []):
            maxima.append(dict(run=name,arm=arm,cases=len(group),columns=len(group)*722,**{k:max(float(t[k]) for t in group) for k in ('physical','eq','vv','hh','db','phase')},
                **{k:sum(int(t[k]) for t in group) for k in ('physical_misses','eq_misses','field_misses')}))
table('batch-checks',outcomes);table('maxima',maxima)
trials=[];score=[]
for key in CASES[1::2]:
    pairs=[]
    for i in range(3):
        rv=[]
        for arm in ('stock','both'):
            p=root/'normal'/key/f'time{arm}{i}.json'
            m=read(p);ref=read(root/'auto'/key/(arm+'.json'))
            assert m['fields']==ref['fields'] and m['scene']==ref['scene']
            row=stats(p)
            rv.append(row)
            trials.append(dict(case=key,rep=i,arm=arm,backend=m['backend'],n=m['n'],**row,fields=m['fields']))
        pairs.append({k:100*(rv[1][k]/rv[0][k]-1) for k in rv[0] if rv[0][k]})
    score.append(dict(case=key,wins=sum(v['wall']<0 for v in pairs),**{k:median(v[k] for v in pairs) for k in pairs[0]}))
table('automatic-timing',trials);table('automatic-percent',score)
print('Automatic',sum(s['wins'] for s in score),{k:round(median(s[k] for s in score),2)for k in pairs[0]})
for name in ('notch','insert'):
    for tag in ('stock','near','far','both','ref'):
        baseline=read(root/'raw'/name/(tag+'.json'))
        replay=read(root/'replay'/name/(tag+'.json'))
        assert all(baseline[k]==replay[k] for k in ('fields','mesh','scene','batches','n','proxy','radial','panels'))
print('Replay matched all ten captures')
