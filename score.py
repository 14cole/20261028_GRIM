"""Offline aggregation. One row per candidate and actual reference, no duplicated trials."""
from pathlib import Path
import json,csv,io,math,statistics,hashlib,sys
from collections import defaultdict
from statistics import median
d=Path(__file__).resolve().parent/'results'
def read(name):
    return json.loads((d/name).read_bytes())
def csv_text(rows):
    buf=io.StringIO()
    t=csv.DictWriter(buf,list(rows[0]),lineterminator='\n')
    t.writeheader()
    t.writerows(rows)
    return buf.getvalue()
def summary(s):
    p=s['parts']
    assert len(p)==2 and all(t['shared_query_targets']==p[0]['shared_query_targets'] for t in p)
    return dict(n=s['n'],threads=s['threads'],seed=s['rep'],seconds=s['seconds'],
        assembly=s['stages']['hmatrix_assembly'],factor=s['stages']['factorization'],
        peak_MiB=s['peak'],operators_MiB=sum(i['retained_bytes'] for i in p)/2**20,
        queries=sum(i['geometry_coefficients'] for i in p)//p[0]['shared_query_targets'],
        rank=max(i['max_rank'] for i in p),condition=s['condition'],rhs=s['rhs'],
        corrected=s['events'].get('corrected',0),fields=s['fields'])
def metrics(ref,tag):
    rr=[x['audit'][tag] for x in ref['batches']]
    return dict(physical=max(x[0] for x in rr),equil=max(x[1] for x in rr),
                physical_misses=sum(x[2] for x in rr),eq_misses=sum(x[3] for x in rr),
                **ref['comparisons'][tag])
def compile_tables(finish=False):
    r=defaultdict(dict)
    audit=[]
    perf=[]
    for x in read('runs.json'):
        k=x['key'];tag=x['tag']
        assert tag not in r[k] and x['quality'] and x['backend'] in ('cpu_hmatrix','cpu')
        r[k][tag]=x
        if x['backend']=='cpu_hmatrix':
            perf.append(dict(case=k,tag=tag,mode=x['arm'],**summary(x)))
        if not tag.startswith('time'):
            assert [a['shape'] for a in x['batches']]==[[x['n'],w] for w in (256,105,256,105)]
    for k,case in r.items():
        assert len({s['scene'] for s in case.values()})==1
        for rt,ref in case.items():
            for tag in ref.get('comparisons',{}):
                trial=case[tag]
                assert ref['mesh']==trial['mesh'] and ref['n']==trial['n']
                assert all(p['b']==q['b'] for p,q in zip(ref['batches'],trial['batches']))
                audit.append(dict(case=k,reference=rt,tag=tag,**metrics(ref,tag),**summary(trial)))
    lookup={(x['case'],x['tag']):x for x in audit}
    def accept(x):return x['eq_misses']==x['physical_misses']==x['misses']==0
    def groups(label,names,cands):
        rows=[]
        for k in names.split():
            for v in cands:
                if (k,v) not in lookup:
                    if finish:raise AssertionError((k,v))
                    continue
                x=lookup[k,v]
                rows.append(x)
        if rows:
            print(label,len(rows),'comparisons',sum(x['physical_misses'] for x in rows),sum(x['eq_misses'] for x in rows),sum(x['misses'] for x in rows),
                  'max',*('%.4g'%max(x[c] for x in rows) for c in ('physical','equil','peak','db','phase')),'failed',[(x['case'],x['tag']) for x in rows if not accept(x)])
        return rows
    media='skew750 contrast40 contrast100 cyl384 cyl768 offset insert insert35 offsetP2 weak core loss stack ecc extreme'
    s=groups('layers standard',media,['base'])
    u=groups('layers rows',media,['rows'])
    print('improved',*[sum(y[c]<x[c] for x,y in zip(s,u)) for c in ('physical','equil','peak')])
    for c in ['queries','operators_MiB','rank','peak_MiB']:
        ratios=[y[c]/x[c] for x,y in zip(s,u)]
        if ratios:print(c,'median and maximum ratios',median(ratios),max(ratios))
    groups('solving stress','contrast100 extreme ecc',['g0','g1','g2'])
    groups('tighter stress','contrast100 extreme ecc',['q0','q1','q2'])
    sh='fansmall ramp strips freshstrips smallcards'
    groups('sheets',sh,['light'])
    controls='notch fin shield lip prism magnet gap islands bridge loose backed foil'
    for k in controls.split():
        if 'integrated' in r[k]:
            assert r[k]['integrated']['fields']==r[k]['base']['fields'],k
    groups('inactive',controls,['integrated'])
    for k in sh.split():
        if 'light' in r[k]:
            a,b=(r[k][v] for v in ('together','light'))
            for f in ['mesh','fields','batches','parts','rhs','seeds']:assert a[f]==b[f],(k,f)
            assert b['events']['deferred']==b['events']['restored']==2
            print(k,*[round(r[k][t]['peak'],2) for t in ('base','together','light')])
    for k in ('contrast100','extreme','ecc'):
        if 'parallel' in r[k]:
            for t in ['parallel','guard','calibrated']:
                if t in r[k]:assert r[k][t]['fields']==r[k]['g0']['fields'],(k,t)
            if 'clean' in r[k]:
                assert r[k]['clean']['fields']==r[k]['base']['fields']
                assert r[k]['clean']['batches']==r[k]['base']['batches']
                assert 'guard_checks' not in r[k]['clean']['events']
    periods=[]
    for k in ('cards','fan','contrast100','extreme','ecc'):
        arms=['base','together','light'] if k=='cards' else ['together','light'] if k=='fan' else ['base','scoped']
        for arm in arms:
            base=[]
            for i in range(1,2 if k=='fan' else 4):
                tag='time'+str(i)+arm
                if tag in r[k]:base.append(summary(r[k][tag]))
                elif finish:raise AssertionError((k,tag))
            if not base:continue
            assert len({a['fields'] for a in base})==1
            if k in ('cards','fan') and arm=='light' and 'time1together' in r[k]:
                assert base[0]['fields']==r[k]['time1together']['fields']
            if arm=='scoped':assert base[0]['fields']==r[k]['g0']['fields']
            if arm=='base' and 'base' in r[k]:assert base[0]['fields']==r[k]['base']['fields']
            row=dict(case=k,arm=arm,runs=len(base),**{key:median(b[key] for b in base) for key in base[0] if key!='fields'})
            periods.append(row)
            print(k,arm,len(base),*[round(row[c],2) for c in ('seconds','peak_MiB','assembly','operators_MiB')])
    if finish:
        assert len(lookup)>=50
        for k in controls.split():assert r[k]['base']['parts']==r[k]['integrated']['parts']
        for k in ['extreme','ecc','contrast100']:assert 'calibrated' in r[k] and 'clean' in r[k]
        assert r['fansmall']['lean']['fields']==r['fansmall']['integrated']['fields']
    return {'audit.csv':csv_text(audit),'runs.csv':csv_text(perf),'medians.csv':csv_text(periods) if periods else ''}
if __name__=='__main__':
    for name,source in compile_tables('--final' in sys.argv).items():(d/name).write_text(source)
