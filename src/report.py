"""Export compact, non-sensitive coverage tables. Raw arrays and process IDs stay local."""
from pathlib import Path
import json,csv,hashlib,sys
import numpy as np
from validate import compare

def table(name,rows):
    with (Path('tables')/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys()),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def sweeps():
    totals=[]; jobs=[]; comps=[]
    for fp in sorted(Path('raw').glob('*-*.json')):
        d=json.loads(fp.read_text())
        tag=d['tag']
        case=tag.split('-')[0]
        base=Path('raw',case+('-main2' if case=='pair' else '-main'))
        comparator=json.loads(base.with_suffix('.json').read_text())
        assert d['snapshot']==comparator['snapshot'] and d['f']==comparator['f']
        x=np.load(fp.with_suffix('.npy'))
        assert x.shape==(len(d['f']),361,2)
        assert hashlib.sha256(x.tobytes()).hexdigest()==d['digest']
        ref=np.load(base.with_suffix('.npy'))
        e=d['exec']
        results={r['f']:r for r in d['finished']}
        runs={r['f']:r for r in d['jobs']}
        assert len(results)==len(d['f'])==len(d['finished']) and set(results)==set(d['f'])
        plan=next(p for p in d['plans'] if p['workers']==e['workers'])
        predicted={j['frequency']:j['backend'] for j in plan['jobs']}
        assert set(predicted)==set(d['f'])
        for i,f in enumerate(d['f']):
            result=results[f]
            worker=runs.get(f,{})
            stages=result['stages']
            row=dict(tag=tag,ghz=f,n=result['n'],cpus=worker.get('cpus',0),
                     granted=worker.get('grant',0),start=worker.get('start'),end=worker.get('end'),
                     done=result['t'],predicted=predicted[f],backend=result['backend'],gate=result['gate'],
                     parent_retry=not worker.get('ok',False),retries=len(result['attempts']),
                     errors='/'.join(a['error'] for a in result['attempts']),
                     lost_seconds=sum((a.get('wall_seconds') or 0) for a in result['attempts']),
                     condition=result['cond'],rank=max([a.get('max_rank',0) for a in result['ranks']]+[0]),
                     inverse=result['irank'],retained_mib=sum(r.get('retained_bytes',0) for r in result['ranks'])/2**20,
                     requests=sum(r.get('geometry_coefficients',0) for r in result['ranks']))
            for name in ['operators','hmatrix_assembly','factorization','condition_estimation','linear_solve','rhs_compression','far_field']:
                row[name]=stages.get(name,0)
            jobs.append(row)
            a=compare(x[i],ref[i])
            vv,hh=a.pop('field')
            comps.append(dict(tag=tag,ghz=f,identical=x[i].tobytes()==ref[i].tobytes(),VV=vv,HH=hh,**a))
        here=[c for c in comps if c['tag']==tag]
        have=[j for j in jobs if j['tag']==tag]
        s=dict(tag=tag,geometry=d['name'],pool=d['pool'],cap=d['budget'],allowed=e['memory_budget_gib'],
               reserved=e['peak_reserved_gib'],width=e['workers'],concurrent=e['maximum_active_workers'],
               finished=len(results),planned_dense=sum(k=='dense' for k in predicted.values()),
               actual_dense=sum(r['backend']=='cpu' for r in have),attempts=sum(r['retries'] for r in have),
               parent=sum(j['parent_retry'] for j in have),gate=d['gates'],seconds=d['wall'],rss=d['peak_mib'][0],pss=d['peak_mib'][1],
               worst=max(max(r['VV'],r['HH']) for r in here),over=sum(r['over'] for r in here),
               db=max(r['db'] for r in here),phase=max(r['phase'] for r in here),digest=d['digest'])
        totals.append(s)
        print(tag,e['workers'],s['actual_dense'],'retry',s['attempts'],s['parent'],round(s['seconds'],2),
              round(s['rss']),'MiB',s['gate'],'%.2g'%s['worst'],s['over'])
    table('sweeps',totals);table('jobs',jobs);table('fields',comps)

def contrast():
    runs=[];scores=[]
    for fp in sorted(Path('raw').glob('*_*.json')):
        r=json.loads(fp.read_text())
        runs.append(r)
        d=dict((k,r[k]) for k in ['case','arm','fold','trial','gates','condition','requests','retained','inverse'])
        d.update(n=4*r['n']*r['degree'],rank=max(r['ranks']+[0]),wall=r['wall'],rss=r['rss'],
                 assembly=r['stages'].get('hmatrix_assembly',0),factor=r['stages'].get('factorization',0))
        for scope in ['total','solve','operator']:
            vals=[q[scope] for q in r.get('checks',[]) if scope in q]
            for i,k in enumerate(['physical','eq','nphysical','neq']):
                d[scope+'_'+k]=(max if i<2 else sum)(v[i] for v in vals) if vals else ''
        d.update(vv=r.get('field',['',''])[0],hh=r.get('field',['',''])[1])
        for k in ['over','db','phase']:d[k]=r.get(k,'')
        d['digest']=r['digest']
        scores.append(d)
    table('contrast',scores)
    Path('tables/contrast.json').write_text(json.dumps(runs,allow_nan=False,indent=1)+'\n')
if __name__=='__main__':
    if 'sweeps' in sys.argv:sweeps()
    if 'contrast' in sys.argv:contrast()
if __name__=='__main__' and 'sweeps' in sys.argv and Path('raw/ibc-fault.npy').exists():
    a=np.load('raw/ibc-fault.npy')
    b=np.load('raw/ibc-smart.npy')
    freq=json.loads(Path('raw/ibc-fault.json').read_text())['f']
    table('replay',[dict(ghz=f,unchanged=v.tobytes()==w.tobytes(),maximum=max(compare(v,w)['field'])) for f,v,w in zip(freq,a,b)])
if __name__=='__main__' and 'timing' in sys.argv:
    from statistics import median
    from collections import defaultdict
    groups=defaultdict(list)
    for row in json.loads(Path('tables/contrast.json').read_bytes()):
        if row['fold']=='timed':groups[row['case'],row['arm']].append(row)
    results=[]
    for (k,arm),rows in sorted(groups.items()):
        med=lambda key:median(x[key] for x in rows)
        s=dict(case=k,arm=arm,runs=len(rows),wall=med('wall'),smallest=min(x['wall'] for x in rows),largest=max(x['wall'] for x in rows),rss=med('rss'),
               retained=med('retained'),queries=med('requests'),max_rank=max(max(r['ranks']) for r in rows))
        for stage in ['hmatrix_assembly','factorization','linear_solve','rhs_compression']:
            s[stage]=median(r['stages'].get(stage,0.) for r in rows)
        results.append(s)
    table('timing',results)
