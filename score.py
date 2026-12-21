"""Stand-alone Linux research score and audit verifier. Standard library only."""
from pathlib import Path
import gzip,json,math,csv
from collections import defaultdict
from statistics import median as med

SIZES=['shield15','magnet10','notch10','fin9']
PANEL=['notch','lip','ramp','prism','backed','insert','islands','loose']
CONTROLS=['p2','legacy','notchDense']
NAMES=SIZES+PANEL+CONTROLS
COHORT=dict.fromkeys(SIZES[:3],'above_cut')
COHORT.update(dict.fromkeys(PANEL,'budget'))
COHORT.update(dict.fromkeys(['fin9','notchDense'],'dense'))
COHORT.update(dict.fromkeys(['p2','legacy'],'negative'))
KEYS=['seconds','cold','operators','assembly','factor','peak']
def ensure(ok,msg):
    if not ok:raise ValueError(msg)
def finite(x):
    if isinstance(x,float):ensure(math.isfinite(x),'nonfinite')
    if isinstance(x,list):
        for v in x:finite(v)
    if isinstance(x,dict):
        for v in x.values():finite(v)
def load(paths):
    for p in paths:
        with gzip.open(p) as f:
            for line in f:
                row=json.loads(line)
                finite(row)
                yield row
def value(d,k):
    if k in ('seconds','cold','peak'):return d[k]
    s=d['stages']
    return s[dict(assembly=('hmatrix_assembly' if d['backend']=='cpu_hmatrix' else 'operators'),
                  operators='operators',factor='factorization')[k]]
def change(a,b):
    ensure(a>0 and b>0,'nonpositive measurement')
    return 100*(b/a-1)
def equal(a,b,keys):
    return all(a.get(k)==b.get(k) for k in keys.split())
def basic(d):
    ensure(not d.get('error'),str(d.get('error')))
    ensure(d['quality'] and 0<d['condition']<=1e6 and d['precision']=='complex128','failed gate')
    ensure(d['backend'] in ('cpu_hmatrix','cpu') and not d['retries'],'attempt changed')
    ensure(len(d['fields'])==len(d['mesh'])==64,'digest')
    ensure(d['cold']>=d['seconds'] and d['mesh_count']>0,'elapsed or mesh')
    ensure(d['n']>0 and d['seconds']>0 and d['peak']>0,'invalid size or timing')
    if d['backend']=='cpu_hmatrix':
        ensure(d['seeds'] and len(d['factors'])>=1,'missing rank or validation evidence')
        for f in d['factors']:
            ensure(f['validation_seed'] in d['seeds'],'seed mismatch')
            ensure(f['max_sampled_backward_error']<=1e-12,'solver sample')
    if d['arm']=='trial':
        ensure(bool(sum(d['calls'].values()))==(d['case'] not in ('p2','legacy')),'unexpected path')
def pair(a,b):
    basic(a)
    basic(b)
    ensure(a['arm']=='base' and b['arm']=='trial','arms')
    ensure(equal(a,b,'case rep cpu mesh scene degree n GHz cap fields condition backend policy forecasts seeds rhs angle factors precision warnings'),'unmatched work or numerical drift')
    return {k:change(value(a,k),value(b,k)) for k in KEYS}
def rows(data):
    by=defaultdict(list)
    for r in data:by[r['case']].append(r)
    result=[]
    for name,rs in by.items():
        ensure(name in COHORT,'bad key')
        if any(r.get('error') for r in rs):
            result.append(dict(case=name,cohort=COHORT[name],flag='refusal',count=len(rs)))
            continue
        if len(rs)!=6:
            result.append(dict(case=name,cohort=COHORT[name],flag='incomplete',count=len(rs)))
            continue
        ensure([r['rep'] for r in rs]==[0,0,1,1,2,2] and rs[0]['arm']==rs[3]['arm']==rs[4]['arm'],'order')
        a,b=([r for r in rs if r['arm']==arm] for arm in ('base','trial'))
        comparisons=[pair(l,r) for l,r in zip(a,b)]
        d=a[0]
        st=dict(case=name,cohort=COHORT[name],flag='complete',count=len(rs),n=d['n'],backend=d['backend'],
            GHz=d['GHz'],cap=d['cap'],degree=d['degree'],same_across_seeds=len({r['fields'] for r in rs})==1,
            condition=max(r['condition'] for r in rs),p1_fixed=b[0]['calls'].get('p1_fixed',0),
            warnings=d['warnings'],touching=b[0]['calls'].get('p1_touching',0),rhs=d['rhs'],angular_fallback=sum(
            z.get('fallback_columns',0) for v in d['angle'].values() for z in v),
            solver_wins=sum(c['seconds']<0 for c in comparisons),
            cold_wins=sum(c['cold']<0 for c in comparisons),
            first=rs[0]['arm'],solver_best=min(c['seconds'] for c in comparisons),
            solver_worst=max(c['seconds'] for c in comparisons),
            assembly_share=med(value(x,'assembly')/x['seconds'] for x in a),
            factor_share=med(value(x,'factor')/x['seconds'] for x in a))
        for k in KEYS:
            st[k+'_base']=med(value(t,k) for t in a)
            st[k+'_trial']=med(value(t,k) for t in b)
            st[k+'_pct']=med(c[k] for c in comparisons)
        if d['factors']:
            fs=d['factors']
            st.update(operator_sum_MiB=sum(t['retained_bytes'] for t in fs)/2**20,
                inverse_sum_MiB=sum(t['inverse'][-1]['bytes'] for t in fs)/2**20,
                operator_rank=max(t['max_rank'] for t in fs),
                inverse_rank=max(p['max_rank'] for t in fs for p in t['inverse']),
                coefficients=sum(t['geometry_coefficients'] for t in fs),
                max_sampled=max(t['max_sampled_backward_error'] for r in rs for t in r['factors']))
        result.append(st)
    return sorted(result,key=lambda v:NAMES.index(v['case']))
def accuracy(record,raw):
    key=record['case'].removesuffix('rich')
    arms=record['audit']
    ref=arms['ref']
    if any(a.get('error') for a in arms.values()):
        return dict(case=key,flag='refusal')
    basic(ref)
    ensure(ref['backend']=='cpu' and ref['rhs']==722,'direct dense columns')
    ensure(sum(z['shape'][1] for z in ref['batches'])==722,'reference coverage')
    d=arms['trial']
    for arm,a in arms.items():
        if arm=='ref':continue
        basic(a)
        ensure(a['reference_mesh'] and a['reference_batches'],'reference mismatch')
        same=[r for r in raw if r['case']==key and not r.get('error')]
        ensure(len(same)==6 and all(equal(a,r,'mesh scene degree n GHz backend fields precision') for r in same),'timing arm mismatch')
        ensure(all(z['precision']=='complex128' for z in ref['batches']),'reference dtype')
        if 'base' in arms:ensure(a['batches']==d['batches'],'captured solutions changed')
    ensure(all(b['shape'][0]==ref['n'] and b['shape'][1]>0 for b in ref['batches']),'wrong control dimensions')
    for arm,a in arms.items():
        if arm=='ref':continue
        ensure(a['scene']==ref['scene'] and a['mesh']==ref['mesh'] and a['n']==ref['n'],'different dense mesh')
        ensure([(b['b'],b['shape']) for b in a['batches']]==[(b['b'],b['shape']) for b in ref['batches']],'dense RHS')
        for b in ref['batches']:
            c=b[arm]
            ensure(0<=max(c['p_over'],c['e_over'])<=c['either']<=b['shape'][1],'invalid counts')
            if c['physical']>1e-12 or c['scaled']>1e-12:ensure(c['either']>0,'unreported residual exception')
    v=d['vs_dense']
    ensure(0<=v['misses']<=722 and (max(v['field'])<=1e-10 or v['misses']>0),'unreported field exception')
    z=[b['trial'] for b in ref['batches']]
    counts=[sum(b[k] for b in z) for k in ('p_over','e_over','either')]
    miss=counts[-1]+v['misses']
    return dict(case=key,flag='over_limit' if miss else 'pass',n=d['n'],captured=len(arms)-1,
        audit_cap=d['cap'],dense_cap=record['ref_cap'],dense_threads=record['ref_threads'],
        dense_peak=ref['peak'],dense_forecast=d['forecasts']['dense'],
        physical=max(b['physical'] for b in z),equilibrated=max(b['scaled'] for b in z),
        p_over=counts[0],e_over=counts[1],either=counts[2],
        VV=v['field'][0],HH=v['field'][1],field=max(v['field']),field_over=v['misses'],
        dB=v['db'],degrees=v['phase'],below60=v['below60'],below80=v['low'],null=v['null'],
        solution_block_diff=max(b['relative'] for b in z))
def aggregate(table,data):
    keys=[v['case'] for v in table]
    if not table or any(v['flag']!='complete' for v in table):return dict(status='incomplete')
    d=dict(n=len(keys),names=keys,wins=sum(v['solver_wins'] for v in table),
           cold_wins=sum(v['cold_wins'] for v in table),pairs=len(keys)*3)
    for k in KEYS:
        m=[v[k+'_pct'] for v in table]
        summary=dict(median=med(m),min=min(m),max=max(m))
        if len(m)>1:
            omits=[med(m[:i]+m[i+1:]) for i in range(len(m))]
            summary.update(omit_min=min(omits),omit_max=max(omits))
        if k!='peak':
            for arm in ('base','trial'):
                summary[arm+'_sum']=sum(value(v,k) for v in data if v['arm']==arm and v['case'] in keys)
        d[k]=summary
    return d
def write(name,table):
    with open(name,'w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in table for k in row)),lineterminator='\n')
        w.writeheader()
        w.writerows(table)
def analyze():
    data=list(load(sorted(Path('.').glob('main*.gz'))+[Path('controls0.gz')]))
    table=rows(data)
    ensure(len(table)==len(NAMES),'missing group')
    audits=[accuracy(a,data) for a in load(sorted(Path('.').glob('audit*.gz')))]
    ensure(sorted(r['case'] for r in audits)==sorted(NAMES),'audit coverage')
    write('cases.csv',table)
    write('audits.csv',sorted(audits,key=lambda v:NAMES.index(v['case'])))
    scores={cohort:aggregate([r for r in table if r['cohort']==cohort],data) for cohort in sorted(set(COHORT.values()))}
    scores['audits']={r['case']:r['flag'] for r in audits}
    scores['fields_equal_all_seeds']=all(v.get('same_across_seeds') for v in table)
    Path('scores.json').write_text(json.dumps(scores,allow_nan=False,indent=2)+'\n')
if __name__=='__main__':analyze()
