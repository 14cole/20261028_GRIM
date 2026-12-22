"""Regenerate G2D-0057 tables with only the Python standard library."""
from pathlib import Path
import io,csv,json,math,statistics as st,sys,hashlib
root=Path(__file__).resolve().parent
d=root/'results'
def load(file):return json.loads((d/file).read_bytes())
def amounts(a):
    b=a['parts']
    return dict(n=a['n'],threads=a['threads'],rank=max(p['max_rank'] for p in b),operator=sum(p['retained_bytes'] for p in b)/2**20,
        queries=sum(p['geometry_coefficients'] for p in b)//b[0]['shared_query_targets'],condition=a['condition'],
        rss=a['peak'],seconds=a['seconds'],assembly=a['stages']['hmatrix_assembly'],factor=a['stages']['factorization'],
        norms=a['stages']['hmatrix_norms'],cond_s=a['stages']['condition_estimation'],
        check=a['stages']['hmatrix_norms']+a['stages']['condition_estimation'])
def group(file):
    data=load(file)
    r={(a['key'],a['tag']):a for a in data}
    assert len(r)==len(data)
    audits=[]
    for (key,tag),ref in r.items():
        assert ref['quality'] and ref['seconds']>0 and ref['peak']>0
        if tag.startswith('time'):continue
        assert [b['shape'] for b in ref['batches']]==[[ref['n'],j] for j in [256,105,256,105]]
        for name,e in ref.get('comparisons',{}).items():
            v=r[key,name]
            assert v['backend']=='cpu_hmatrix'
            assert all(ref[k]==v[k] for k in ('mesh','scene','n'))
            assert all(a['b']==b['b'] for a,b in zip(ref['batches'],v['batches']))
            z=[k['audit'][name] for k in ref['batches']]
            assert all(math.isfinite(w) and w>=0 for b in z for w in b)
            audits.append(dict(case=key,tag=name,reference=tag,physical=max(i[0] for i in z),equil=max(i[1] for i in z),
                phys_miss=sum(i[2] for i in z),eq_miss=sum(i[3] for i in z),**e,**amounts(v)))
    return r,audits
def show(label,grid):
    print(label,len(grid),'misses',*[sum(t[k] for t in grid) for k in ('phys_miss','eq_miss','misses')],
      'worst',*['%.4g'%max(t[k] for t in grid) for k in ('physical','equil','peak','db','phase')])
def tables(final):
    r,qa=group('runs.json')
    w,pa=group('portable.json')
    t={'audit.csv':qa,'portable.csv':pa}
    for label,refs in [('seed',('scout','seeds','extra')),('other',('refnew',)),('panel',('compared','scout','seeds')),('thread',('audit4',))]:
        for arm in (['wide'] if label=='thread' else ['old','pow']):
            q=[x for x in qa if x['reference'] in refs and x['tag'].startswith(arm) and (label!='panel' or x['tag'].endswith('0'))]
            if q:show(label+' '+arm,q)
            if final:assert len(q)==dict(seed=15,other=6,panel=15,thread=3)[label]
    for k in ['contrast100','extreme','skew750']:
        for m in ('old','pow'):
            a=[x for x in qa if x['case']==k and x['tag'].startswith(m)]
            print(k,m,len(a),sum(x['misses'] for x in a),max(x['peak'] for x in a))
    for k in ('ramp','strips','fansmall','loose'):
        for attr in ('batches','condition','rhs','fields','parts','mesh','scene'):
            assert w[k,'paired'][attr]==w[k,'light'][attr]
    show('portable',pa)
    grid={}
    for x in qa:
        if x['tag'][:3] in ('pow','old'):
            key=(x['case'],x['tag'][3:])
            assert x['tag'][:3] not in grid.setdefault(key,{})
            grid[key][x['tag'][:3]]=x
    assert all(len(y)==2 for y in grid.values())
    if final:assert len(grid)==33
    for arm in ('old','pow'):show('unique '+arm,[v[arm] for v in grid.values()])
    def compare(v):
        a,b=v['old'],v['pow']
        return dict(case=a['case'],rep=a['tag'][3:],n=a['n'],old=a['peak'],new=b['peak'],old_misses=a['misses'],new_misses=b['misses'],
            old_eq=a['equil'],new_eq=b['equil'],old_rank=a['rank'],new_rank=b['rank'],
            storage_percent=100*(b['operator']/a['operator']-1),query_percent=100*(b['queries']/a['queries']-1))
    pairs0=[compare(v) for v in grid.values()]
    print('worse',sum(a['new']>a['old'] for a in pairs0))
    t['selection.csv']=pairs0
    norms=[]
    for (k,tag),p in r.items():
        if tag!='verify':continue
        if (k,'base') not in r:
            assert k in ('freshstrips','freshmagnet','freshbacked','skew1500')
            for f in ('fields','condition','rhs','scene','seeds'):
                assert p[f]==r[k,'time1base'][f]==r[k,'time1fast'][f],(k,f)
            continue
        a=r[k,'base']
        for field in ('fields','batches','mesh','scene','seeds','condition','rhs'):
            assert a[field]==p[field],(k,field)
        assert len(p['norm'])==2 and all(j['used']==1 for j in p['norm'])
        assert all(x['max_rank']>0 for x in p['parts'])
        norms.append(dict(case=k,base_hash=a['fields'],verified_hash=p['fields'],n=p['n'],extra_bytes=sum(y['retained_bytes']-x['retained_bytes'] for x,y in zip(a['parts'],p['parts']))))
    assert len(norms)==18
    t['scope.csv']=norms
    show('norms',[x for x in qa if x['reference']=='ref'])
    normref=[x for x in qa if x['reference']=='normref']
    if normref:show('timed transfer',normref)
    if final:assert len(normref)==4
    if final:
        q={x['tag']:x for x in qa if x['reference']=='replay'}
        assert set(q)=={'basecheckbase','fused','guarded','strengthened'}
        for f in ('fields','batches','mesh','scene','seeds','condition','rhs'):
            assert r['skew1500','basecheckbase'][f]==r['skew1500','fused'][f]==r['skew1500','verify'][f]
        for f in ('physical','equil','phys_miss','eq_miss','peak','misses'):
            assert q['basecheckbase'][f]==q['fused'][f]
        assert all(q[k]['eq_miss']==0 for k in ('guarded','strengthened'))
        assert all(u['phys_miss']==0 and u['misses']==0 for u in q.values())
        print('6k replay equilibrated misses',[(key,u['eq_miss']) for key,u in q.items()])
        for k in ('old','pow'):
            for case in grid.values():
                assert case[k]['phys_miss']==case[k]['eq_miss']==0
        assert all(v['pow']['misses']==0 for v in grid.values())
        assert all(a['phys_miss']==a['eq_miss']==a['misses']==0 for a in pa)
        for u in qa:
            if u['reference'] in ('ref','audit4','normref'):
                assert u['phys_miss']==u['misses']==0
                if u['case']!='skew1500':assert u['eq_miss']==0
    pairs=[]
    for k in ('cards','contrast100','extreme','skew1500','freshmagnet','freshstrips','freshbacked'):
        base,new=('paired','light') if k=='cards' else ('old','pow') if k in ('contrast100','extreme') else ('base','fast')
        group0=w if k=='cards' else r
        common={}
        case=[]
        for i in (1,2,3):
            names=['time'+str(i)+arm for arm in (base,new)]
            if not all((k,n) in group0 for n in names):
                if final:raise AssertionError((k,names))
                continue
            u,v=[group0[k,n] for n in names]
            for f in ('n','scene','threads','seeds'):assert u[f]==v[f]
            if base!='old':
                assert u['fields']==v['fields'] and u['condition']==v['condition']
            else:
                for name,j in zip((base,new),(u,v)):
                    assert j['fields']==group0[k,name+'2']['fields']
            for name,j in zip((base,new),(u,v)):
                assert j['fields']==common.setdefault(name,j['fields'])
            if base=='paired':assert u['parts']==v['parts']
            row=dict(case=k,before=base,after=new,round=i,first=base if i!=2 else new)
            for key,x in amounts(u).items():
                y=amounts(v)[key]
                row[key+'_a']=x
                row[key+'_b']=y
                row[key+'_pct']=100*(y/x-1) if x else 0.
            pairs.append(row);case.append(row)
        if case:
            print(k,len(case),'paired medians wall/check/peak/store/queries',*[round(st.median(row[x+'_pct'] for row in case),3) for x in ['seconds','check','rss','operator','queries']])
    t['pairs.csv']=pairs
    for k in ('weak','stack','ecc','contrast100'):
        z=[load('physics-'+k+'-'+m+'.json') for m in ('dense','old','pow')]
        assert all(0<min(x['power_min']) and max(x['power_max'])<1.000001 for x in z)
        print(k,'bistatic',[x['error']['peak'] for x in z])
    for chan in ('TE','TM'):
        filename='full-skew3750-'+chan+'.json'
        if not final and not (d/filename).exists():continue
        a=load(filename);prev=load('previous.json')[chan]
        assert a['mesh']==prev['mesh'] and a['n']==15000
        for j,pair in enumerate(a['batches']):
            assert pair['pow0']['reprojection']<1e-12
            assert pair['rhs']==prev['batches'][j]['rhs']
        assert prev['reference']==a['reference']
        assert a['vs']['pow0']['misses']==0
        assert all(b['pow0']['total'][2:]==[0,0] for b in a['batches'])
        print(chan,prev['reference']==a['reference'],a['vs']['pow0']['peak'],max(v['pow0']['total'][1] for v in a['batches']))
    if final:
        for k,tag in r:
            if tag in ('verify','wide') or tag.endswith('fast'):
                assert all(j['max_rank']>0 for j in r[k,tag]['parts'])
                assert all(j['used']==1 for j in r[k,tag]['norm'])
            if tag.startswith('pow'):assert r[k,tag]['events']['layers']==2
        for k in ['cyl384','cyl768','extreme']:
            series=[v for v in load('series.json') if v['case']==k]
            assert len(series)==3
            for channel in (0,1):
                assert max(abs(i['err'][channel]-series[-1]['err'][channel]) for i in series)<1.e-10
        for case in ('contrast100','extreme','skew750'):
            for idx in range(6 if case!='skew750' else 3):
                old,pow2=(r[case,arm+str(idx)] for arm in ('old','pow'))
                assert old['seeds']==pow2['seeds'] and old['mesh']==pow2['mesh'] and old['scene']==pow2['scene']
                assert pow2['events']['layers']==2
        for a in ['wide','pow2']:
            assert r['contrast100',a]['events']['layers']==2
        assert r['contrast100','wide']['fields']==r['contrast100','pow2']['fields']
        assert len(pairs)==21 and len(pa)==12
        for file,count in [('checks',9),('sheet',9),('regression',188),('kit',6),('norm-suite',188)]:
            log=(d/(file+'.txt')).read_text()
            assert ('Ran %d tests'%count) in log and '\nOK\n' in log
    return t
if __name__=='__main__':
    assert __debug__
    if '--write' not in sys.argv:
        used=set()
        for line in (root/'SHA256SUMS').read_text().splitlines():
            digest,name=line.split('  ',1)
            p=root/name
            assert root in p.resolve().parents and name not in used and not p.is_symlink()
            assert hashlib.sha256(p.read_bytes()).hexdigest()==digest,name
            used.add(name)
        assert {'results/runs.json','results/portable.json','verify.py'}<=used
        print(len(used),'checksums passed')
    for name,rows in tables('--partial' not in sys.argv).items():
        b=io.StringIO()
        writer=csv.DictWriter(b,list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
        if '--write' in sys.argv:(d/name).write_bytes(b.getvalue().encode())
        else:assert b.getvalue()==(d/name).read_text()
