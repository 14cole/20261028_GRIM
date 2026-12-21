"""Regenerate CSV and totals from the read-only per-scene measurements."""
import json, math, csv, sys
from pathlib import Path
from statistics import median as med
from collections import defaultdict

FAMILIES=dict(pec='notch fin',impedance='shield lip',sheet='ramp strips',dielectric='prism magnet',
              coating='foil backed',nested='offset insert',multiple='gap islands',sheet_body='bridge loose')
FAMILY={c:k for k,v in FAMILIES.items() for c in v.split()}
SIZES={'trial':'notch:2.8','first':'shield:2.8 ramp:3.25 prism:2.5 backed:2.8 offset:2.6 gap:2.7 bridge:2.2',
       'second':'fin:2.4 lip:3.4 strips:3.6 magnet:2.7 foil:2.1 insert:2.4 islands:2.3 loose:2.3','large':'prism:3.7 bridge:3.7 notch:4.6'}
LABELS={'standard':'before','nested':'after','maps':'versus_dense'}
WIDTHS=[2,24,180,256]
def paths(small=False):
    for name,group in SIZES.items():
        if small and name=='large':continue
        for pair in group.split():
            key,s=pair.split(':')
            yield (Path('trial.json') if name=='trial' else Path(name,key+'.json')),key,float(s),name
def finite(x):
    if isinstance(x,float):assert math.isfinite(x)
    elif isinstance(x,list):
        for v in x:finite(v)
    elif isinstance(x,dict):
        for v in x.values():finite(v)
def screen(d,key,scale,g):
    finite(d)
    assert key==d['case'] and d['scale']==scale
    arms=d['arms']
    modes=list(LABELS) if g in ['large','second'] else ['standard','nested']
    assert set(arms)==set(modes+['dense'])
    assert len({(r['mesh'],r['scene'],r['n']) for r in arms.values()})==1
    assert all(0<r['condition']<=1e6 and r['seconds']>r['bench']>=0 for r in arms.values())
    assert len({tuple(arms[m]['components']) for m in modes})==1
    assert len(arms['standard']['components'])==2
    assert [b['size'] for b in d['batches']]==[256,105]*2
    op=d['operators']
    assert len(op)==2
    for o in op:
        assert o['n']==arms['dense']['n']
        assert o['existing']==o['near']+o['dense_far']+o['existing_far']
        assert o['nested']==sum(o[k] for k in ['near','dense_far','leaf','transfer','coupling'])
        assert o['lists']>0 and len(o['random'])==3
    for mode in modes[1:]:
        records=d['maps' if mode=='maps' else 'operators']
        assert len(records)==2
        for r in records:
            assert r['calls'] and r['build']>0
            assert [row['width'] for row in r['times']]==WIDTHS
            for row in r['times']:
                for k in ['base','trial']:assert len(row[k])==6 and min(row[k])>0
    if g=='large':
        assert d['matched']==[18,18]
        for i,part in enumerate(d['paired']):
            keys={(r['step'],r['mode']) for r in part}
            assert len(part)==len(keys)==18 and keys=={(i,m) for i in range(6) for m in modes}
            for r in part:
                assert r['hashes']==d['exemplars'][r['mode']][2*i:2*i+2]
                assert 0<r['setup']<r['total'] and abs(r['total']-r['setup']-r['solve'])<1e-7
    return modes
def bench(records):
    row=dict(setup=sum(r['build'] for r in records),product_error=max(v['error'] for r in records for v in r['times']))
    for i,w in enumerate(WIDTHS):
        def total(k,j):return sum(r['times'][i][k][j] for r in records)
        row['width'+str(w)]=med(total('trial',j)/total('base',j) for j in range(6))
    return row
def case_rows(d,g,modes):
    op=d['operators']
    for m in modes:
        a=d['arms'][m]
        ref=d[LABELS[m]]
        b=[r[m] for r in d['batches']]
        c=dict(group=g,family=FAMILY[d['case']],case=d['case'],n=a['n'],GHz=d['ghz'],mode=m,
               condition=a['condition'],physical=max(r['physical'] for r in b),equilibrated=max(r['scaled'] for r in b),
               over=sum(r['over'] for r in b),VV=ref['field'][0],HH=ref['field'][1],field=max(ref['field']),
               misses=ref['misses'],dB=ref['db'],deg=ref['phase'],below80=ref['low'],null=ref['null'],
               operator_bytes=sum(o['existing'] for o in op),inverse_bytes=sum(o['inverse_bytes'] for o in op),
               observed_seconds=a['seconds']-a['bench'])
        if m=='standard':
            c['assembly_fraction']=a['stages']['hmatrix_assembly']/c['observed_seconds']
            c['factor_fraction']=a['stages']['factorization']/c['observed_seconds']
        if m!='standard':
            rec=d['operators' if m=='nested' else 'maps']
            c.update(bench(rec))
            c['vs_current']=max(d['change' if m=='nested' else 'versus_standard']['field'])
            if m=='nested':
                c.update(payload_ratio=sum(o['nested'] for o in op)/c['operator_bytes'],
                         near_fraction=sum(o['near'] for o in op)/c['operator_bytes'],
                         random_error=max(max(o['random']) for o in op),
                         list_rank=max(max(o['list_ranks']) for o in op),
                         target_rank=max(max(o['left_ranks']) for o in op),
                         source_rank=max(max(o['right_ranks']) for o in op))
            else:
                assert sum(o['base_bytes'] for o in rec)==c['inverse_bytes']
                c.update(payload_ratio=1+sum(o['extra_bytes'] for o in rec)/c['inverse_bytes'],
                         largest_block=max(max(o['blocks']) for o in rec))
        yield c
def timed(d):
    a=d['arms']['standard']
    t=defaultdict(float)
    for part in d['paired']:
        for r in part:
            for k in ('total','solve','setup'):t[r['mode'],r['step'],k]+=r[k]
    for m in LABELS:
        def vals(k,mode=m):return [t[mode,i,k] for i in range(6)]
        ratios=[x/y for x,y in zip(vals('total'),vals('total','standard'))]
        yield dict(case=d['case'],n=a['n'],mode=m,setup=med(vals('setup')),solve=med(vals('solve')),
                   total=med(vals('total')),ratio=med(ratios),min_ratio=min(ratios),max_ratio=max(ratios),
                   faster=sum(x<1 for x in ratios),standard_observed=a['seconds']-a['bench'])
def totals(data):
    t={'cases':len(data),'columns':722*len(data)}
    for k in ('condition','physical','equilibrated','field','dB','deg','null','product_error','random_error','vs_current'):
        if k in data[0]:t[k]=max(x[k] for x in data)
    for k in ('over','misses','below80'):t[k]=sum(x[k] for x in data)
    for k in ['assembly_fraction','factor_fraction','payload_ratio','setup']+['width'+str(i) for i in WIDTHS]:
        if k not in data[0]:continue
        v=[x[k] for x in data]
        family=[med(x[k] for x in data if x['family']==f) for f in set(x['family'] for x in data)]
        t[k]=dict(median=med(v),minimum=min(v),maximum=max(v),family_median=med(family),
                  below_one=sum(a<1 for a in v),without_airfoil=med(x[k] for x in data if x['case']!='foil'))
    return t
def save(name,items):
    with open(name,'w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in items for k in r)),lineterminator='\n')
        out.writeheader()
        out.writerows(items)
def report(small=False):
    rows=[]
    pairs=[]
    for path,key,s,g in paths(small):
        d=json.loads(path.read_text())
        modes=screen(d,key,s,g)
        rows.extend(case_rows(d,g,modes))
        if g=='large':pairs.extend(timed(d))
    summary={}
    for m in LABELS:
        for part in ('all','panel','large'):
            tab=[r for r in rows if r['mode']==m and (part=='all' or (part=='large')==(r['group']=='large'))]
            if tab:summary[m+'_'+part]=totals(tab)
    if not small:
        save('results.csv',rows)
        save('timed.csv',pairs)
        Path('summary.json').write_text(json.dumps(summary,allow_nan=False,indent=2)+'\n')
    return summary
if __name__=='__main__':
    assert __debug__ and len(sys.argv)==1
    report()
