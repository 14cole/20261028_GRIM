"""Offline verification of published observations. Standard library only. No solver execution."""
import csv,json,statistics,math,hashlib
from pathlib import Path
def check(ok,text):
    if not ok:raise ValueError(str(text))
def read(name):
    with Path('tables',name+'.csv').open() as f:return list(csv.DictReader(f))
def data(name):return json.loads(Path('tables',name+'.json').read_text())
def close(a,b):return math.isclose(float(a),float(b),rel_tol=1.e-12,abs_tol=1.e-24)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def same(a,b):check(close(a,b),(a,b))
def med(v):return statistics.median(list(v))
if Path('SHA256SUMS.txt').exists():
    for line in Path('SHA256SUMS.txt').read_text().splitlines():
        h,name=line.split('  ',1)
        check(sha(name)==h,name)
check(sha('correction.patch')=='adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c','overlay')
def generation():
    rows={r['tag']:r for r in data('generations')}
    for item in read('generations'):
        tag=item['tag']
        row=rows[tag]
        check(item['sha']==row['sha'] and row['gate'] and row['n']==4500,tag)
        if row['checks']:
            for channel in [0,1]:
                cells=[q for q in row['checks'] if q[0]==channel]
                check(sum(q[2] for q in cells)==361,(tag,channel))
            same(max(q[3]for q in row['checks']),item['ph'])
            same(max(q[4]for q in row['checks']),item['eq'])
            for field,i in [('bad_ph',5),('bad_eq',6)]:
                same(sum(q[i]for q in row['checks']),item[field])
    def misses(tag):return sum(x[5] for x in rows[tag]['checks'])
    check(rows['v0base']['sha']==rows['v0fix']['sha']==rows['vfirst']['sha'],'clean digest')
    check(all(misses(k)==48 for k in ('vbase','vwide','vfirst','voff','v0base','v0fix','v10base')),'misses')
    check(2842 in rows['voff']['samples'][1] and 2819 not in rows['voff']['samples'][1],'windows rows')
    check(rows['voff']['target']['seed']==101 and 2819 in rows['vguidedbase']['samples'][1],'target')
    check(rows['v2fix']['events'][1]['sweep_compression']['generation_discards']==1,'QR version')
    for k,t in [('v2',2),('vguided',7),('v10',10)]:
        fix=rows[k+'fix']
        old=rows[k+'base']
        check(bool(fix['injected'])==(k!='vguided'),k)
        for row in [fix,old]:
            calls=[c for c in row['calls']if c[0]==1]
            check([i for i,c in enumerate(calls,1) if c[1]!=c[2]]==[t],k)
        check({q[1]for q in old['checks']if q[0]==1}=={0,1},k)
        check({q[1]for q in fix['checks']if q[0]==1}=={1},k)
        check(fix['sha']==rows['v10fix']['sha'] and misses(k+'fix')==0,k)
        check(fix['events'][1]['generation_replayed_columns']==27*t,k)
    for i in [0,10]:
        for variant in ['base','fix']:
            timed=[rows[f'vt{i}-{j}{variant}'] for j in (1,2)]
            check(all(x['sha']==rows[f'v{i}{variant}']['sha'] for x in timed),(i,variant))
            print('generation',i,variant,round(med(z['wall']for z in timed),3),round(med(z['rss']for z in timed),1))
def high():
    old={(r['case'],r['arm']):r for r in read('prior')}
    raw=data('contrast')
    local={(r['case'],r['arm']):r for r in raw if r['fold']=='audit'}
    reports={(r['case'],r['arm']):r for r in read('contrast') if r['fold']=='audit'}
    check(len(reports)==len(local),'coverage')
    for pair,r in local.items():
        if pair in old:check(r['digest']==old[pair]['digest'],pair)
        check(sum(x['columns']for x in r['checks'])==722,pair)
        d=reports[pair]
        for name in ('total','operator','solve'):
            vals=[x[name]for x in r['checks']if name in x]
            if vals:
                for i,k in enumerate(['physical','eq','nphysical','neq']):
                    same(d[name+'_'+k],(max if i<2 else sum)(v[i]for v in vals))
        check(r['digest']==d['digest'],pair)
        for k in ['requests','retained','condition','over','phase','db']:same(d[k],r[k])
        for i,k in enumerate(['vv','hh']):same(d[k],r['field'][i])
        if 'series' in r:check(max(r['series']['error'])<8.3e-5,pair)
    joined={**old,**reports}
    cases=sorted(k for k,a in joined if a=='dense')
    check(len(cases)==18,'case count')
    for arm in ['W','R','E','I','F']:
        rows=[joined[k,arm]for k in cases]
        check({r['case']for r in rows if r['gates']=='False'}=={'big','fine'},arm)
        counts=[sum(int(r[n])for r in rows)for n in ('total_nphysical','total_neq','over')]
        print('contrast',arm,len(rows)*722,counts,'field exceptions',[(x['case'],int(x['over']))for x in rows if int(x['over'])])
    for t in read('timing'):
        matched=[r for r in raw if r['case']==t['case'] and r['arm']==t['arm'] and r['fold']=='timed']
        check(len(matched)==int(t['runs']),t)
        for r in matched:check(r['digest']==local[r['case'],r['arm']]['digest'],(r['case'],r['arm']))
        for k in ['wall','rss','retained']:same(med(r[k]for r in matched),t[k])
    print('audit observations',len(local),'timed observations',len(raw)-len(local))
def grants():
    rows=read('sweeps')
    jobs=read('jobs')
    capacity=read('capacity')
    fields=read('fields')
    check(len({r['tag'] for r in rows})==len(rows),'unique sweeps')
    for r in rows:
        tag=r['tag']
        cohort=[a for a in jobs if a['tag']==tag]
        same(len(cohort),r['finished'])
        same(len({j['ghz'] for j in cohort}),len(cohort))
        same(sum(int(j['retries'])for j in cohort),r['attempts'])
        same(sum(j['backend']=='cpu'for j in cohort),r['actual_dense'])
        check(float(r['reserved'])<=float(r['allowed'])<=float(r['cap']) and r['gate']=='True',tag)
        same(max(max(float(q['VV']),float(q['HH']))for q in fields if q['tag']==tag),r['worst'])
        same(sum(int(q['over'])for q in fields if q['tag']==tag),r['over'])
    for c in capacity:
        same(float(c['limit'])-int(c['live'])-int(c['need']),c['margin'])
        check((float(c['margin'])>=0)==(c['ok']=='True'),c['tag'])
    for case,count in [('roomy',10),('tight',10),('pair',5),('ibc',6)]:
        batch=data(case+'-accuracy')
        check(len(batch)==len({j['f']for j in batch})==count,case)
        for x in batch:check(sum(q['columns'] for q in x['checks'])==722,case)
        for which in ['candidate','reference']:
            vals=[q[which] for x in batch for q in x['checks']]
            print(case,which,'maximum',*(max(q[i] for q in vals)for i in [0,1]),'misses',*(sum(q[i] for q in vals)for i in [2,3]))
        for r in rows:
            if not r['tag'].startswith(case+'-') or r['tag'].endswith('-audit'):continue
            tag=r['tag'].split('-')[1]
            check(all(tag in rec['fields']for rec in batch),tag)
            equal=sum(tag in rec['equal_capture']for rec in batch)
            err=max(max(rec['fields'][tag]['field'])for rec in batch)
            print(r['tag'],round(float(r['seconds']),2),round(float(r['rss'])),r['attempts'],equal,'%.3g'%err)
    print('sweeps',len(rows),'frequency jobs',len(jobs),'copy checks',len(capacity))
if __name__=='__main__':
    high()
    generation()
    grants()

def side():
    subset=data('resonance')
    by={(x['case'],x['arm']):x for x in subset if x['fold']=='audit'}
    for r in subset:
        pair=(r['case'],r['arm'])
        check(r['digest']==by[pair]['digest'] and r['gates'],pair)
        if r['fold']=='audit':
            check(sum(x['columns']for x in r['checks'])==722,pair)
            check(not any(x['total'][2] or x['total'][3] for x in r['checks']),pair)
    for k in ['z188','z190','z192','z7','z900']:
        values=[by[k,a] for a in ['I','F','A']]
        check(len(set(x['requests']for x in values))==1 and len(set(x['retained']for x in values))==1,k)
        print(k,'number of field misses',*(r['over'] for r in values))
    check([by['z190',a]['over'] for a in ['I','F','A']]==[150,83,0],'1.90 GHz')
    check(by['z7','A']['over']==0 and by['z900','A']['over']==32,'exceptions')
    for k in ['z900','zdirect']:
        check(by[k,'I']['over']==by[k,'A']['over']==32 and by[k,'Z']['over']==0,k)
    check(len(subset)==35 and len(by)==25,"directed coverage")
    for method in ("I","Z"):
        runs=[x for x in subset if x["case"]=="z900" and x["fold"]=="timed" and x["arm"]==method]
        check(len(runs)==2,method)
        print("core 900",method,"median seconds",round(med(x["wall"]for x in runs),3))
    check(len(subset)==len(read('resonance')),'exception record count')
    for method in ['I','F','A']:
        runs=[x for x in subset if x['case']=='z190' and x['fold']=='timed' and x['arm']==method]
        check(len(runs)==2,method)
        print('1.90 GHz',method,'median seconds',round(med(x['wall']for x in runs),3))
if __name__=='__main__':
    side()
    print('All evidence checks passed')
