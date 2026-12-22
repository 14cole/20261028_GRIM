"""Rebuild the report tables using the standard library and the compact records."""
import sys,json,statistics as st,csv,math,io,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
out=root/'results'
def read(n):return json.loads((out/n).read_bytes())
families=dict(pec=['notch','fin'],impedance=['shield','lip'],sheet=['ramp','strips'],dielectric=['prism','magnet'],
    coating=['foil','backed'],nested=['offset','insert'],multiple=['gap','islands'],mixed=['bridge','loose'])
fam={c:f for f,p in families.items() for c in p}
transfer=['freshstrips','freshmagnet','freshbacked','freshlip']
scale=['talon','pebbles','sails']
extra=['cyl192','cyl384','cyl768','extreme','ecc','loss','stack','contrast100','offsetP2','finP3','skew1500']
def tier(k):
    if k in fam:return 'panel'
    if k in transfer:return 'warped'
    if k in scale:return 'new'
    assert k in extra,k
    return 'control'
def metrics(r):
    s,b=r['stages'],r['parts']
    return dict(wall=r.get('wall'),solver=r['seconds'],assembly=s.get('hmatrix_assembly',s.get('compressed_assembly',s['operators'])),
        operators=s['operators'],factor=s['factorization'],rss=r['peak'],rhs=r['rhs'],cond=r['condition'],
        requests=sum((x['geometry_coefficients'] or 0)/(x.get('shared_query_targets') or 1) for x in b),
        rank=max([x['max_rank'] or 0 for x in b]+[0]),op_mib=sum(x['retained_bytes'] or 0 for x in b)/1048576,
        endpoints=r['endpoint'].get('eligible',0),regular=r['regular'].get('accepted',0),fallback=sum(v for k,v in r['regular'].items() if k!='accepted'))
def summarize(records,final):
    data={(u['key'],u['tag']):u for u in records}
    assert len(data)==len(records)
    audits=[]; pairs=[]; timed=[]; diff_fields=[]
    for (k,tag),r in data.items():
        assert r['quality'] and r['seconds']>0 and r['peak']>0
        if tag.startswith('time'):
            a=data[k,r['mode']+r['method']]
            assert all(a[b]==r[b] for b in ('scene','backend','n','seeds','threads')),(k,tag)
            if a['fields']!=r['fields']:diff_fields.append([k,tag])
            timed.append(dict(tier=tier(k),case=k,tag=tag,n=r['n'],mode=r['mode'],backend=r['backend'],**metrics(r)))
            continue
        if not tag.startswith('ref'):continue
        assert r['backend']=='cpu' and len(r['batches'])==4
        for name,e in r['comparisons'].items():
            b=data[k,name]
            assert r['mesh']==b['mesh'] and r['scene']==b['scene'] and r['n']==b['n']
            assert [z['shape'] for z in b['batches']]==[[r['n'],i] for i in (256,105,256,105)]
            assert [z['b'] for z in b['batches']]==[z['b'] for z in r['batches']]
            v=[z['audit'][name] for z in r['batches']]
            assert all(math.isfinite(x) and x>=0 for row in v for x in row)
            assert all(math.isfinite(x) and x>=0 for x in e.values())
            audits.append(dict(tier=tier(k),case=k,tag=name,n=b['n'],backend=b['backend'],threads=b['threads'],
                physical=max(z[0] for z in v),equil=max(z[1] for z in v),p_miss=sum(z[2] for z in v),
                eq_miss=sum(z[3] for z in v),**e,**metrics(b)))
    print('Timed digest mismatches',len(diff_fields),diff_fields[:4])
    if final:assert not diff_fields
    for k in [*fam,*transfer,*scale]:
        arms=[('stock','joint')]
        if k in transfer:arms.extend([('stock','stream'),('radial','joint'),('stock','radial')])
        for mode in (('auto','compressed') if k in fam else ('compressed',)):
            for base,new in arms:
                for j in range(3):
                    tags=[(k,'time'+mode+x+str(j)) for x in [base,new]]
                    if not all(y in data for y in tags):
                        if final:raise AssertionError(tags)
                        continue
                    a,b=[data[y] for y in tags]
                    assert all(a[x]==b[x] for x in ('scene','backend','n','threads','seeds')),(k,j)
                    first=base if a['started_ns']<b['started_ns'] else new
                    left,right=metrics(a),metrics(b)
                    row=dict(tier=tier(k),family=fam.get(k,k),case=k,mode=mode,comparison=base+'-'+new,
                        first=first,round=j,n=a['n'],backend=a['backend'])
                    for m in ('wall','solver','assembly','operators','factor','rss','cond','rhs','op_mib','requests','rank'):
                        x,y=left[m],right[m]
                        row[m+'_base']=x;row[m+'_candidate']=y
                        row[m]=100*(y/x-1) if x else None
                    pairs.append(row)
    def group(seq,keys):
        g={}
        for a in seq:g.setdefault(tuple(a[z] for z in keys),[]).append(a)
        return g
    casekeys=['tier','mode','comparison','family','case']
    scores=['wall','solver','assembly','operators','factor','rss','cond','rhs','op_mib','requests','rank']
    def reduce(seq,keys):
        ans=[]
        for key,items in group(seq,keys).items():
            if keys==casekeys and len(items)!=3:continue
            u=dict(zip(keys,key))
            for m in scores:
                v=[a[m] for a in items if a[m]!=None]
                u[m]=st.median(v) if v else None
            u.update(members=len(items),wins=sum(a['wall']<0 for a in items),low=min(a['wall'] for a in items),high=max(a['wall'] for a in items))
            ans.append(u)
        return ans
    merged=reduce(pairs,casekeys)
    families0=reduce(merged,casekeys[:-1])
    whole=reduce(families0,casekeys[:-2])
    for t in whole:
        key=[t[k] for k in casekeys[:3]]
        match=lambda a:[a[k] for k in casekeys[:3]]==key
        cases=[a for a in merged if match(a)];raw=[a for a in pairs if match(a)]
        if not raw:continue
        t['cases']=len(cases);t['cases_won']=sum(a['wall']<0 for a in cases)
        t['pairs_won']=sum(a['wall']<0 for a in raw)
        t['seconds_before']=sum(a['wall_base'] for a in raw);t['seconds_after']=sum(a['wall_candidate'] for a in raw)
        print('/'.join(key),len(cases),t['cases_won'],t['pairs_won'],[round(t[s],2) for s in scores[:6]])
    sensitivity=[]
    for mode in ('auto','compressed'):
        panel=[q for q in merged if q['tier']=='panel' and q['mode']==mode]
        if len(panel)!=16:continue
        for label in ['exclude_foil','second_only',*families]:
            sub=[a for a in panel if (a['case']!='foil' if label=='exclude_foil' else a['case']==families[a['family']][1] if label=='second_only' else a['family']!=label)]
            val=reduce(reduce(sub,casekeys[:-1]),casekeys[:-2])[0]
            sensitivity.append(dict(excluding=label,**val))
    for k,items in group(audits,['tier','tag']).items():
        print('/'.join(k),len(items),[sum(a[m] for a in items) for m in ('p_miss','eq_miss','misses')],
              ['%.3g'%max(a[m] for a in items) for m in ('physical','equil','peak','db','phase')])
    if final:
        assert len(timed)==16*12+4*12+3*6 and len(pairs)==(32+16+3)*3
        assert len(audits)==64+16+6+42+8
        assert all(d['p_miss']==d['eq_miss']==d['misses']==0 for d in audits if d['tier']=='panel' and d['threads']==1)
        assert len(sensitivity)==20
    return {'audits':audits,'timed':timed,'pairs':pairs,'cases':merged,'families':families0,'totals':whole,'sensitivity':sensitivity}
def main():
    write='--write' in sys.argv
    partial='--partial' in sys.argv
    assert __debug__
    if not write and not partial:
        keys=set()
        for line in (root/'SHA256SUMS').read_text().splitlines():
            code,key=line.split('  ',1)
            path=root/key
            assert root in path.resolve().parents and not path.is_symlink() and key not in keys
            assert code==hashlib.sha256(path.read_bytes()).hexdigest(),key
            keys.add(key)
        assert {'results/observations.json','score.py','panels.c','results/audits.csv'}<=keys
        print(len(keys),'checksums verified')
    data=read('observations.json')
    tables=summarize(data,not partial)
    if not partial:
        sys.path.insert(0,str(root))
        from validate_extra import check
        check(read,out,data)
    for name,rows in tables.items():
        if not rows:continue
        s=io.StringIO()
        w=csv.DictWriter(s,list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
        p=out/(name+'.csv')
        if write:p.write_bytes(s.getvalue().encode())
        elif not partial:assert p.read_text()==s.getvalue(),name
if __name__=='__main__':main()
