"""Summarize Linux timing telemetry and compare every complex sample to its matched main."""
import csv,json,hashlib,math
from pathlib import Path
from collections import defaultdict
from statistics import median
import numpy as np
from validate import compare
root=Path('tables')
def write(name,data):
    if not data:return
    with (root/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def main():
    groups=defaultdict(list)
    cells=[]
    jobs=[]
    changes=[]
    plans=[]
    totals=defaultdict(list)
    for path in sorted(Path('raw').glob('*.json')):
        case,variant=path.stem.split('-')
        tag=variant.rstrip('12')
        if case=='air' and tag=='both':tag='shim+schedule' if variant=='both' else 'linked+schedule'
        r=json.loads(path.read_text())
        freqs=r['f']
        assert freqs==list(range(1,11))
        data=np.load(path.with_suffix('.npy'))
        assert data.shape==(10,361,2) and np.isfinite(data).all()
        assert hashlib.sha256(data.tobytes()).hexdigest()==r['digest']
        assert r['gates'] and sorted(row['f'] for row in r['finished'])==freqs
        info=r['exec']
        assert info['computed_frequencies']==10 and info['reused_frequencies']==0
        assert info['peak_reserved_gib']<=r['budget']+1e-10 and info['cpu_budget']==4
        events=r['jobs']
        assert sorted(j['f'] for j in events)==freqs
        deferred={a['frequency_ghz'] for a in info['memory_deferrals']}
        assert {j['f'] for j in events if not j.get('ok')}==deferred
        assert info['units_deferred_for_memory']==len(deferred)
        peak=np.load('raw/'+path.stem+'-samples.npz')['ts'][:,1:].max(axis=0)
        assert np.array_equal(peak,r['peak_mib'])
        assert peak[0]<=1024*r['budget']
        for j in events:
            live=[k for k in events if k['start']<=j['start']<k['end']]
            assert len(live)<=info['maximum_active_workers']
            assert sum(k['cpus'] for k in live)<=4
            assert sum(k['grant'] for k in live)+info['interpreter_reservation_gib']<=r['budget']+1e-8
        for i,p in enumerate(r['plans']):
            plans.append(dict(case=case,arm=variant,query=i,workers=p['workers'],worker_room_gib=p['available'],
                              expected=','.join(a['backend'] or 'unknown' for a in p['jobs']),
                              job_ghz=','.join(str(a['frequency']) for a in p['jobs'])))
        matched=Path('raw',case+'-main'+(variant[-1] if variant[-1:].isdigit() else '')+'.npy')
        if not matched.exists():matched=Path('raw',case+'-main1.npy')
        ref=np.load(matched) if matched.exists() else None
        err=[]
        records=[]
        for i,f in enumerate(freqs):
            u=next(a for a in r['finished'] if a['f']==f)
            j=next(a for a in events if a['f']==f)
            assert u['gate'] and u['cond']>0 and np.isfinite(u['cond'])
            ranks=u['ranks']
            node=dict(case=case,arm=variant,ghz=f,n=u['n'],cpus=j['cpus'],grant_gib=j['grant'],start=j['start'],
                      end=j['end'],finish=u['t'],elapsed=j['end']-j['start'],predicted=u['selection'],backend=u['backend'],
                      parent_retry=f in deferred,failures=len(u['attempts']),condition=u['cond'],
                      retry_wall_s=sum(z.get('wall_seconds',0.) for z in u['attempts']),
                      retry_errors=' '.join(a.get('error','unknown') for a in u['attempts']),
                      operator_rank=max([a.get('max_rank',0) for a in ranks],default=0),
                      inverse_rank=u['irank'],coefficients=sum(a.get('geometry_coefficients',0) for a in ranks),
                      retained_mib=sum(a.get('retained_bytes',0) for a in ranks)/2**20)
            for k in ('operators','hmatrix_assembly','hmatrix_validation','factorization','condition_estimation','linear_solve','rhs_compression','far_field'):
                node[k+'_s']=(u['stages'] or {}).get(k,0)
            jobs.append(node)
            records.append(node)
            if ref is not None:
                z=compare(data[i],ref[i])
                row=dict(case=case,arm=variant,reference=matched.stem,ghz=f,identical=data[i].tobytes()==ref[i].tobytes(),
                         vv=z['field'][0],hh=z['field'][1],over=z['over'],db=z['db'],phase=z['phase'],
                         weak=z['low'],weak_error=z['low_error'])
                changes.append(row)
                err.append(row)
        item=dict(case=case,arm=variant,policy=tag,wall=r['wall'],cap_gib=r['budget'],effective_gib=info['memory_budget_gib'],reserved_gib=info['peak_reserved_gib'],
                  workers=info['workers'],active=info['maximum_active_workers'],rss_mib=peak[0],pss_mib=peak[1],
                  private_mib=peak[2],samples=r['samples'],gates=r['gates'],deferred=len(deferred),
                  retries=sum(n['failures'] for n in records),
                  retry_sum=sum(n['retry_wall_s'] for n in records),hfill_sum=sum(n['hmatrix_assembly_s'] for n in records),
                  dense=sum(n['backend']=='cpu' for n in records),
                  op_sum=sum(n['operators_s'] for n in records),factor_sum=sum(n['factorization_s'] for n in records),
                  worker_sum=sum(n['elapsed'] for n in records),equal_frequencies=sum(j['identical'] for j in err),
                  maximum=max([max(j['vv'],j['hh']) for j in err],default=None),input_sha=r['snapshot'],fields_sha=r['digest'])
        groups[case,tag].append(item)
        cells.append(item)
    output=[]
    for (case,tag),rows in sorted(groups.items()):
        def med(k,arm=tag):return median(t[k] for t in groups[case,arm])
        row=dict(case=case,arm=tag,runs=len(rows),workers=med('workers'),active=med('active'))
        for key in ('wall','rss_mib','pss_mib','op_sum','factor_sum'):
            row[key]=med(key)
            row[key+'_pct']=100*(med(key)/med(key,'main')-1) if groups.get((case,'main')) and med(key,'main') else None
        row.update(retries=sum(x['retries'] for x in rows),deferred=sum(x['deferred'] for x in rows))
        output.append(row)
        print(case,tag,len(rows),'workers',row['workers'],*(round(row[k] or 0,2) for k in ('wall','wall_pct','rss_mib','op_sum_pct')),row['retries'],row['deferred'])
    for name,data in [('sweeps',cells),('summary',output),('frequencies',jobs),('fields',changes),('plans',plans)]:write(name,data)
if __name__=='__main__':main()
