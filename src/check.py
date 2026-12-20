"""Offline arithmetic and consistency checks on the compact evidence. No solver imports."""
import csv,json,math,hashlib,statistics
from pathlib import Path
def read(x):
    with Path('tables',x+'.csv').open() as f:return list(csv.DictReader(f))
def require(test,what):
    if not test:raise ValueError(what)
def close(a,b):return math.isclose(float(a),float(b),rel_tol=1.e-12,abs_tol=1.e-23)
if Path('SHA256SUMS.txt').is_file():
    for line in Path('SHA256SUMS.txt').read_text().splitlines():
        h,p=line.split('  ',1)
        require(hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p)
require(hashlib.sha256(Path('correction.patch').read_bytes()).hexdigest()=='adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c','correction')
sweeps={r['tag']:r for r in read('sweeps')}
jobs=read('jobs')
comparisons=read('fields')
for tag,d in sweeps.items():
    js=[j for j in jobs if j['tag']==tag]
    cs=[c for c in comparisons if c['tag']==tag]
    require(len(cs)==len(js)==int(d['finished'])==len(set(x['ghz'] for x in js)),tag+' count')
    require([x['ghz'] for x in js]==[x['ghz'] for x in cs],tag+' frequencies')
    for key,values in [('actual_dense',[x['backend']=='cpu' for x in js]),('planned_dense',[x['predicted']=='dense' for x in js]),
                       ('attempts',[int(x['retries']) for x in js]),('parent',[x['parent_retry']=='True' for x in js]),
                       ('over',[int(x['over']) for x in cs])]:
        require(sum(values)==int(d[key]),tag+key)
    require((d['gate']=='True')==all(j['gate']=='True' for j in js),tag+' gate')
    require(close(d['worst'],max(float(c[m]) for m in ['VV','HH'] for c in cs)),tag+' score')
    require(float(d['reserved'])<=float(d['allowed'])+1e-10 and int(d['concurrent'])<=int(d['width']),tag+' budget')
    require(float(d['rss'])>=float(d['pss'])>0,tag+' RSS')
    for x in js:
        if not x['start']:continue
        same=[j for j in js if j['start'] and float(j['start'])<=float(x['start'])<float(j['end'])]
        require(sum(int(j['cpus']) for j in same)<=4,tag+' cpu')
        require(sum(float(j['granted']) for j in same)+.5*int(d['width'])<=float(d['allowed'])+1e-8,tag+' grants')
for case in ['air','magnet','pair','ibc']:
    m=case+('-main2' if case=='pair' else '-main')
    t=case+'-smart'
    a=sweeps[m];b=sweeps[t]
    signature=lambda n:[(j['ghz'],j['n'],j['predicted']) for j in jobs if j['tag']==n]
    require(signature(t)==signature(m),t+' repricing')
    require(0<int(a['planned_dense'])<int(a['finished']),t+' mixed')
    changes=[100*(float(b[k])/float(a[k])-1) for k in ['seconds','rss']]
    print(case,'time/RSS %',*[round(x,2) for x in changes], 'gates',a['gate'],b['gate'],'field',b['worst'])
for r in read('air_bound'):
    a,b=map(float,[r['current_vs_control'],r['control_vs_lu']])
    require(close(r['upper_bound'],b+a*(1+b)),'LU comparison')
contrast=json.loads(Path('tables/contrast.json').read_text())
lookup={(r['case'],r['arm'],r['fold'],r['trial']):r for r in contrast}
require(len(lookup)==len(contrast),'unique runs')
audits={(d['case'],d['arm']):d for d in contrast if d['fold']=='audit'}
timed=[d for d in contrast if d['fold']=='timed']
for c in read('contrast'):
    v=lookup[c['case'],c['arm'],c['fold'],c['trial']]
    require(v['digest']==c['digest'] and close(c['wall'],v['wall']) and close(c['retained'],v['retained']),str(c))
    if v['fold']=='timed':continue
    require([x['columns'] for x in v['checks']]==[256,105,256,105],c['case'])
    require(close(v['field'][0],c['vv']) and close(v['field'][1],c['hh']),'field')
    for name in ['total','operator','solve']:
        seq=[x[name] for x in v['checks'] if name in x]
        if not seq:continue
        for i,k in enumerate(['physical','eq','nphysical','neq']):
            require(close(c[name+'_'+k],(sum if i>=2 else max)(x[i] for x in seq)),k)
        for ph,eq,pc,ec in seq:require((ph>1e-12)==bool(pc) and (eq>1e-12)==bool(ec),'counts')
mismatches=[(x['case'],x['arm'],x['trial']) for x in timed if x['digest']!=audits[x['case'],x['arm']]['digest']]
print('timed / audit digest exceptions',mismatches)
for group in [set(k[0] for k in audits)-{'g400','s1','s3'},set(k[0] for k,x in audits.items() if x['gates'])-{'g400','s1','s3'}]:
    for arm in ['stock','W','I']:
        runs=[audits[k,arm] for k in sorted(group)]
        checks=[z for v in runs for z in v['checks']]
        print(len(runs),arm,'physical / eq / field misses',*(sum(x['total'][i] for x in checks) for i in (2,3)),sum(r['over'] for r in runs),
              'worst field %.3g'%max(max(r['field']) for r in runs))
for arm in ['dense','stock','W','I']:
    seq=[max(audits['c'+str(k),arm]['series']['error']) for k in [256,512,768]]
    require(seq[0]>seq[1]>seq[2],arm+' convergence')
print('OK',len(sweeps),'sweeps',len(jobs),'jobs',len(audits),'audits',len(timed),'timings')
same=read('replay')
require([float(v['ghz']) for v in same if v['unchanged']=='False']==[2.0],'fault isolation')
require(int(sweeps['ibc-fault']['parent'])==1,'fault replay count')
require(max(float(v['maximum']) for v in same)<1.e-10,'fault accuracy')
for rec in read('timing'):
    repeats=[r for r in timed if r['case']==rec['case'] and r['arm']==rec['arm']]
    require(len(repeats)==int(rec['runs']),'timing count')
    require(close(rec['wall'],statistics.median(r['wall'] for r in repeats)),'median')
require(not mismatches,'recheck timing fields against LU')
print('All offline checks passed')
