"""Offline inventory, completeness, identity and numerical cross-checks. Standard library only."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
import csv,hashlib,json,math,re,sys
if not __debug__:
    raise RuntimeError("Use normal assertions")
root=Path(__file__).resolve().parent
d=root/'results'
def read(name):
    with (d/(name+'.csv')).open() as f:
        rows=list(csv.DictReader(f))
    assert rows
    for row in rows:
        assert not any(v is None or v.lower() in ('nan','-nan','inf','-inf') for v in row.values())
    return rows
def close(x,y):assert math.isclose(float(x),float(y),rel_tol=1e-12,abs_tol=1e-24),(x,y)
def inventory():
    existing={f for f in root.rglob('*') if f.is_file() and f!=root/'SHA256SUMS'}
    for item in (root/'SHA256SUMS').read_text().splitlines():
        h,n=item.split('  ',1)
        path=(root/n).resolve()
        assert path in existing and path.is_relative_to(root) and hashlib.sha256(path.read_bytes()).hexdigest()==h
        existing.remove(path)
    assert not existing
def validate(row):
    assert row['n'] and int(row['n'])>0
    for k in ('fields','mesh','scene','reference','solution'):
        assert re.fullmatch('[a-f0-9]{64}',row[k])
    for metric,column,limit in [('phys','phys_misses',1e-12),('eq','eq_misses',1e-12),('peak','field_misses',1e-10)]:
        assert 0<=int(row[column])<=722 and (float(row[metric])>limit)==(int(row[column])>0)
    close(max(float(row[k]) for k in ['vv','hh']),row['peak'])
def audit():
    old={r['case']:r for r in read('baseline')}
    assert len(old)==34
    audits=read('audits')
    assert Counter(r['group']for r in audits)=={'audit':68,'mixed':4,'proj':6,'tile':9,'confirm':12,'check2':6,'overlap':4,'proj0':6,'proj1':4,'margin0':4,'margin1':4}
    seen=set()
    for r in audits+list(old.values()):
        validate(r)
        k=r['case']
        key=r['group'],k,r['arm']
        assert key not in seen
        seen.add(key)
        if r['group']=='audit':
            assert all(r[x]==old[k][x] for x in ['scene','mesh','reference','n'])
        if r['group']in ['tile','check2']:assert r['backend']=='cpu_compressed'
        if r['group']in ['proj','proj0','proj1','confirm','margin0','margin1']:assert r['backend']=='cpu_hmatrix'
    for arm in ['stock','native','repair']:
        rows=[r for r in audits+list(old.values()) if r['group']=='audit' and r['arm']==arm]
        counts=[sum(int(r[m])for r in rows)for m in ['phys_misses','eq_misses','field_misses']]
        assert len(rows)==34
        assert counts=={'stock':[0,4490,1391],'native':[0,4490,1392],'repair':[0,0,0]}[arm]
        print('All-row',arm,'cases',len(rows),'physical, equilibrated, field misses',counts)
    for arm in ['guard','stable','refined']:
        rows=[r for r in audits if r['arm']==arm]
        print(arm,len(rows),'runs, misses',*[sum(int(r[m])for r in rows)for m in ['phys_misses','eq_misses','field_misses']])
    for arm in ['native','repair','ref']:
        rows=sorted((r for r in read('convergence') if r['arm']==arm),key=lambda r:r['case'])
        assert len(rows)==3
        for k in ['vv','hh']:
            for i in [0,1]:assert 3.8<float(rows[i][k])/float(rows[i+1][k])<4.2
    return audits
def clocks(audits):
    index=defaultdict(list)
    for r in read('clocks'):
        index[r['group'],r['case'],r['arm']].append(r)
        assert int(r['warnings'])>=0 and float(r['wall'])>0 and float(r['rss'])>0
        assert int(r['threads'])==1
    paired=read('paired')
    assert len(index)==2*len(paired)==76
    for r in paired:
        k=r['case']
        g=r['group']
        arms=[sorted(index[g,k,r[key]],key=lambda z:z['rep'])for key in ['before','after']]
        assert all(len(a)==3 and len({x['fields']for x in a})==1 and {int(x['rep'])for x in a}=={0,1,2} for a in arms)
        for key in ['scene','n','mesh','reference','backend','policy','budget']:assert len({x[key]for a in arms for x in a})==1
        assert int(r['wins'])==sum(float(a['wall'])>float(b['wall'])for a,b in zip(*arms))
        for key in ['wall','solve','rss','assembly','factor','estimate','cpu','operator_MiB']:
            a,b=[median(float(t[key]) for t in ar) for ar in arms]
            close(a,r[key+'_A'])
            close(b,r[key+'_B'])
            if a:close(100*(b/a-1),r[key+'_pct'])
        for name,ar in zip(['before','after'],arms):
            close(max(float(t['peak']) for t in ar),r['field_'+name])
    for g in ['automatic','compressed']:
        rows=[r for r in paired if r['group']==g]
        assert len(rows)==16 and set(Counter(r['family']for r in rows).values())=={2}
        print(g,sum(int(r['wins'])for r in rows),'wins / 48, median wall %',round(median(float(r['wall_pct'])for r in rows),2))
    installed=read('installed')
    assert Counter(r['root']for r in installed)=={'built':16,'absent':2}
    for r in installed:assert index['compressed',r['case'],r['arm']][0]['fields']==r['digest']
    spots=read('airfoil_spots')
    assert len(spots)==4 and {r['ghz']for r in spots}=={'1','3'}
    assert all(int(r['misses'])==0 and float(r['peak'])<=1e-10 for r in spots)
    bytype=Counter(r['backend'] for r in read('clocks') if r['group']=='automatic')
    assert bytype=={'cpu':96}
    air=read('airfoil')
    for r in air:
        assert r['desktop_63_unknowns']==r['ungraded_check'] and r['linux_68_unknowns']==r['graded_check']
    for arm,wall in [('stock',1295.2323285069724),('shared',1137.5972605740826)]:
        rows=[r for r in air if r['arm']==arm]
        assert {int(r['GHz'])for r in rows}==set(range(1,11)) and len(rows)==10
        close(sum(float(r['linux_wall'])for r in rows),wall)
def tests():
    assert len(read('physics'))==16 and len(read('nulls'))==8
    assert all(float(r['minimum'])<1e-5 and int(r['dark'])>0 for r in read('nulls'))
    loader=json.loads((d/'kernels.json').read_text())
    assert loader['worst']<5e-12 and loader['serial']==60 and loader['threaded']==480 and len(loader['loader_and_fault_checks'])==22
    assert len(json.loads((d/'pressure.json').read_text()))==13
    plan,recovery,cancel=read('resources')
    assert plan['error']=='MemoryError' and cancel['error']=='KeyboardInterrupt'
    assert recovery['returned']=='cpu_compressed' and float(recovery['peak'])<1e-10
    assert len(read('suite'))==4 and all(int(r['count'])==188 and r['result']=='OK'for r in read('suite'))
if __name__=='__main__':
    inventory()
    clocks(audit())
    tests()
    print('Verified published records. This does not repeat numerical solves.')
