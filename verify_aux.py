"""Verify physics, main-only attribution and work counts against the measured paths."""
from pathlib import Path
import json
from score import load,ensure,finite,equal,write,rows,aggregate

def check_untimed(m):
    ensure(m['quality'] and 0<m['condition']<=1e6 and not m['retries'],'solver gate')
    ensure(m['precision']=='complex128' and m['mesh_count']>0,'invalid mesh or precision')
    ensure(m['backend'] in ('cpu','cpu_hmatrix'),'wrong backend')

def check_physics():
    raw=Path('base-series.json').read_bytes()
    ensure(raw==Path('trial-series.json').read_bytes(),'physics mismatch')
    series=json.loads(raw)
    finite(series)
    ensure(len(series)==8,'coverage')
    for name in ('pec','magnetic'):
        cases=[s for s in series if s['case']==name]
        ensure([v['sides'] for v in cases]==[192,384,768,1536],'series')
        for v in cases:
            ensure(len(v['fields'])==64 and 0<v['condition']<=1e6,'unstable')
            if v['order'] is not None:ensure(all(1.95<x<2.05 for x in v['order']),'convergence')
        print(name,'finest',cases[-1]['peak_error'])

def verify_main(data):
    for key in ('insert','backed'):
        x,=load([Path('diag-'+key+'.gz')])
        a=x['measurements']
        ensure(x['case']==key and len(a)==4,'diagnostic cases')
        for m in a.values():check_untimed(m)
        tie=next(d for d in data if d['case']==key and d['arm']=='base')
        ensure(equal(tie,a['hier_auto'],'scene fields mesh n factors rhs seeds'),'diagnostic mismatch')
        ensure(len({v['mesh'] for v in a.values()})==1,'mesh changed')
        ensure(len({tuple(b['b'] for b in v['batches']) for v in a.values()})==1,'inputs changed')
        ref=a['dense_direct']
        ensure(ref['rhs']==722 and sum(b['shape'][1] for b in ref['batches'])==722,'coverage')
        rr=x['results']
        ensure(rr['hier_auto']['angles']==rr['hier_direct']['angles'],'different field misses')
        ensure(not rr['dense_auto']['angles'],'dense misses')
        for k in ('hier_auto','hier_direct'):
            peak=[max(r[k][term]['eq'] for r in ref['batches']) for term in ('retained','operator','total')]
            print(key,k,'field misses',len(rr[k]['angles']),'retained, operator, total',peak)
            ensure(peak[0]<1e-15 and abs(peak[1]-peak[2])<1e-15,'attribution')

def check_notices(data):
    cases=sorted(set(d['case'] for d in data if d['warnings']))
    ensure(cases==['loose','ramp'],'warning coverage')
    for key in cases:
        recs=[]
        for arm in ('base','trial'):
            doc,=load([Path('notice-'+key+'-'+arm+'.gz')])
            m=doc['measurement']
            check_untimed(m)
            tie=next(d for d in data if d['case']==key and d['arm']==arm)
            ensure(equal(m,tie,'scene mesh warnings fields seeds n backend'),'notice mismatch')
            ensure(len(doc['warnings'])==m['warnings'],'warning count')
            recs.append(doc['warnings'])
        ensure(recs[0]==recs[1],'warning changed')
        print(key,recs[0])

def verify_profiles(data):
    out=[]
    for x in load([Path('profiles.gz')]):
        key=x['case']
        tie=next(d for d in data if d['case']==key and d['arm']=='trial')
        overlap,=load([Path('overlap-'+key+'.gz')])
        for y in (x,overlap):
            m=y['measurement']
            check_untimed(m)
            ensure(y['case']==key and equal(tie,m,'scene mesh fields n backend seeds factors angle calls rhs'),'instrumentation drift')
        profile=x['profile']
        row={'case':key,'total_profiled':x['measurement']['seconds']}
        for fn in ('_far_tile','far_block','_near_pair_blocks','cross_approximation'):
            hit,=[v for v in profile if v['fn']==fn]
            row[fn]=hit['seconds']/row['total_profiled']
        groups=overlap['groups']
        hits=sum(g['calls'] for g in groups)
        ensure(hits+overlap['failed']==next(v['count'] for v in profile if v['fn']=='far_block'),'coverage')
        row.update(calls=hits,failed=overlap['failed'],repeat_calls=sum(g['repeat_calls'] for g in groups))
        for w in ('pairs','unique','repeat_whole'):
            row[w]=sum(g[w] for g in groups)
            row[w+'_q2']=sum(g[w]*g['q']**2 for g in groups)
        q=row['pairs_q2']
        ensure(0<=row['repeat_whole_q2']<=q-row['unique_q2']<q,'impossible counts')
        row.update(whole_q2_fraction=row['repeat_whole_q2']/q,pair_q2_fraction=1-row['unique_q2']/q)
        out.append(row)
    ensure(sorted(r['case'] for r in out)==['loose','magnet10','notch10','prism'],'profile keys')
    write('profiles.csv',out)

if __name__=='__main__':
    data=list(load(sorted(Path('.').glob('main*.gz'))+[Path('controls0.gz')]))
    table=rows(data)
    check_physics()
    verify_main(data)
    verify_profiles(data)
    check_notices(data)
    for keys in (['lip','backed','insert','islands','loose'],['notch','ramp','prism']):
        print(keys,aggregate([r for r in table if r['case'] in keys],data)['seconds'])
