"""Read-only evidence check. Python 3.11 or later. No third-party dependencies."""
import csv,gzip,json,sys,io,math
from statistics import median
from pathlib import Path
from collections import Counter
from itertools import chain

FIRST=['notch','shield','ramp','prism','backed','offset','gap','bridge']
SECOND=['fin','lip','strips','magnet','foil','insert','islands','loose']
FAMILY=dict(zip(['pec','impedance','sheet','dielectric','coating','nested','multiple','sheet_body'],zip(FIRST,SECOND)))
def require(ok,why):
    if not ok:raise ValueError(why)
def read(path):
    with gzip.open(path) as fh:return [json.loads(line) for line in fh]
def plan(r):
    return tuple(next((w['cpus'] for w in r['workers'] if w['f']==p['f'] and not w.get('deferred')),4)
                 for p in r['points'])
def deferred(r):
    return sum(bool(w.get('deferred')) for w in r['workers'])
def validate(rows,complete=True):
    require({r['case'] for r in rows}==set(FIRST+SECOND),'coverage')
    for key in FIRST+SECOND:
        group=[r for r in rows if r['case']==key]
        base=group[0]
        arms=['auto','2','4']
        if any(r['width']>1 for r in group if r['arm']=='auto'):arms+=['1']
        require(Counter((r['arm'],r['repeat']) for r in group)==Counter((a,i) for a in arms
                for i in range(3 if complete or key in FIRST else 1)),'matched arms '+key)
        for r in group:
            require(r['budget']==5.5 and (r['reserved'] or 0)<=5.5000001 and r['scene']==base['scene'],'budget/scene')
            require(all(len(z['field'])==2 and z['misses']==0 and max(z['field'])<=1e-10 for z in r['vs_auto']),'schedule error')
            require(1<=r['active']<=r['width']<=4 and (r['arm']=='auto' or int(r['arm'])==r['width']),'width')
            require(r['samples']>0 and r['cold']>=r['wall']>0 and r['rss']>=r['pss']>0,'cost')
            require(len(r['points'])==len(r['vs_auto'])==4 and len(set(p['f'] for p in r['points']))==4,'grid')
            for s,t in zip(base['points'],r['points']):
                require((s['f'],s['n'])==(t['f'],t['n']) and t['gate'] and 0<t['cond']<=1e6,'quality')
            require(sorted(w['f'] for w in r['workers'])==([p['f'] for p in r['points']] if r['width']>1 else []),'coverage')
            for w in r['workers']:
                if w.get('deferred'):
                    require(w['deferred'].startswith('Dense LU and its original-matrix residual copy'), 'unexpected fallback')
                require(0<=w['start']<w['end']<=r['wall'] and w['cpus']*r['width']<=4,'worker')
def audit(rows,checks):
    require(Counter(a['case'] for a in checks)==Counter(FIRST+SECOND),'audit coverage')
    maxima=dict(physical=0,scaled=0,field=0,db=0,phase=0,null=0)
    below=0
    columns=0
    for a in checks:
        group=[r for r in rows if r['case']==a['case']]
        require(Counter(tuple(z['grants']) for z in a['plans'])==Counter(set(plan(r) for r in group)),'plans')
        require([p['f'] for p in a['points']]==[p['f'] for p in group[0]['points']],'audit grid')
        for i,pt in enumerate(a['points']):
            require(set(map(int,pt['checks']))=={plan(r)[i] for r in group},'cpu grant')
            for batches in pt['checks'].values():
                require([b['size'] for b in batches]==[256,105,256,105],'batch')
                for b in batches:
                    require(b['over']==0 and 0<=max(b['physical'],b['scaled'])<=1e-12,'residual')
                    for k in ('physical','scaled'):maxima[k]=max(maxima[k],b[k])
                    columns+=b['size']
        for p in a['plans']:
            same=[r for r in group if plan(r)==tuple(p['grants'])]
            original=[r for r in same if r['case'] in FIRST or r['repeat']==0]
            require(Counter(r['arm'] for r in original)==Counter(p['arms']) and p['matched']==len(original)
                    and all(r['digest']==p['digest'] for r in same),'audit digest '+a['case'])
            require(len(p['diff'])==4,'dense field coverage')
            for d in p['diff']:
                require(d['misses']==0 and max(d['field'])<=1e-10,'field')
                maxima['field']=max(maxima['field'],max(d['field']))
                for k in ('db','phase','null'):maxima[k]=max(maxima[k],d[k])
                below+=d['low']
    return dict(maxima=maxima,replay_columns=columns,below80_per_plan=below)
def compare(rows,complete=True):
    by={(r['case'],r['arm'],r['repeat']):r for r in rows}
    values=[]
    for key in FIRST+SECOND:
        for arm in ['2','4']+(['1'] if (key,'1',0) in by else []):
            pairs=[(by[key,'auto',i],by[key,arm,i]) for i in range(3 if complete or key in FIRST else 1)]
            first=pairs[0][0]
            stat=dict(case=key,family=next(f for f,names in FAMILY.items() if key in names),arm=arm,pairs=len(pairs),
                      auto_width=first['width'],min_n=min(t['n'] for t in first['points']),max_n=max(t['n'] for t in first['points']),
                      deferrals=sum(deferred(y) for x,y in pairs))
            for kind in ('wall','cold','rss','pss','private','first','end_gap','drain','operators','factorization','linear_solve'):
                def val(x):
                    return x[kind] if kind in x else sum(p['stages'][kind] for p in x['points'])
                data=[(val(a),val(b)) for a,b in pairs]
                stat[kind+'_auto']=median(x for x,y in data)
                stat[kind+'_trial']=median(y for x,y in data)
                if kind=='drain':continue
                pct=[(y/x-1)*100 for x,y in data if x]
                stat[kind+'_pct']=median(pct) if pct else None
                if kind=='wall':
                    stat.update(wins=sum(x<0 for x in pct),best=min(pct),worst=max(pct))
            values.append(stat)
    return values
def summarize(values):
    def family(data,k):
        return {f:median(r[k] for r in data if r['family']==f) for f in FAMILY}
    def score(data,k='wall_pct'):
        return median(family(data,k).values())
    d=family(values,'wall_pct')
    return dict(family_wall=d,median_pct={k:score(values,k+'_pct') for k in
                ('wall','cold','rss','pss','private','first','end_gap','operators','factorization','linear_solve')},
                no_foil=score([r for r in values if r['case']!='foil']),
                first_only=score([r for r in values if r['case'] in FIRST]),
                second_only=score([r for r in values if r['case'] in SECOND]),
                leave_one_out={f:median(v for k,v in d.items() if f!=k) for f in FAMILY},
                family_wins=sum(x<0 for x in d.values()),case_wins=sum(r['wall_pct']<0 for r in values),
                pair_wins=sum(r['wins'] for r in values),deferrals=sum(r['deferrals'] for r in values),
                worst_wall=max((r['wall_pct'],r['case']) for r in values),worst_rss=max((r['rss_pct'],r['case']) for r in values))
def result(rows,checks,complete=True):
    validate(rows,complete)
    scores=audit(rows,checks)
    values=compare(rows,complete)
    for arm in ('2','4'):scores[arm]=summarize([r for r in values if r['arm']==arm])
    points=[p for r in rows for p in r['points']]
    scores.update(arms=dict(Counter((r['arm'] for r in rows))),delivered=len(points)*722,
                  backend=dict(Counter(p['backend'] for p in points)),retries=sum(p['failed'] for p in points),
                  max_condition=max(p['cond'] for p in points),
                  worst_vs_auto=max(max(t['field']) for r in rows for t in r['vs_auto']),
                  totals={k:{a:sum(r[k] for r in rows if r['arm']==a) for a in sorted(set(r['arm'] for r in rows))}
                          for k in ('wall','cold')})
    return values,scores
def final_audits():
    raw=read('audits.gz')
    fixed=read('checktile.gz')
    changed={r['case'] for r in raw if any(p['matched']!=len(p['arms']) for p in r['plans'])}
    require(Counter(z['case'] for z in fixed)==Counter(changed),'incorrect replay replacement list')
    for z in fixed:
        require(z['ref']==next(a['ref'] for a in raw if a['case']==z['case']),'reference changed')
    return [r for r in raw if r['case'] not in changed]+fixed
def main():
    initial=read('all.gz')
    extra=read('extra.gz')
    validation=final_audits()
    require(all(r['case'] in SECOND and r['repeat'] in (1,2) for r in extra),'invalid repeats')
    _,earlier=result(initial,validation,False)
    vals,scores=result(initial+extra,validation)
    scores['initial_screen']=earlier
    data=io.StringIO()
    writer=csv.DictWriter(data,fieldnames=list(vals[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(vals)
    for name,contents in [('results.csv',data.getvalue()),('scores.json',json.dumps(scores,indent=2,allow_nan=False)+'\n')]:
        if sys.argv[1:]==['--write']:
            with open(name,'x',newline='') as f:f.write(contents)
        else:require(Path(name).read_text()==contents,name+' mismatch')
    print('Verified',scores['delivered'],'returned values')
if __name__=='__main__':main()
