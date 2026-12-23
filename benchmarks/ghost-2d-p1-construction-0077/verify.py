"""Check SHA-256 inventory and internal consistency without importing solver code."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
from statistics import median
from math import isfinite

here = Path(__file__).resolve().parent
base = here / 'q' / 'results'
if not __debug__:
    raise RuntimeError('Keep assertions enabled')
for line in (here/'SHA256SUMS').read_text().splitlines():
    expected, item = line.split('  ',1)
    p = (here/item).resolve()
    assert here in p.parents and sha256(p.read_bytes()).hexdigest() == expected, item

def read(key):
    with (base/(key+'.csv')).open() as stream:
        return list(csv.DictReader(stream))
def metric(row,key):
    v = float(row[key])
    assert isfinite(v), key
    return v

def worst(rows,key):
    return max(metric(row,key) for row in rows)

audit=read('audit')
assert len(audit)==110
pairs=defaultdict(dict)
for r in audit:
    assert int(r['columns'])==722
    pairs[r['group'],r['case']][r['arm']]=r
assert len(pairs)==55
for d in pairs.values():
    for key in ['case','mesh','scene_sha','field_sha','batch_hash','n','threads','backend']:
        assert d['rc'][key]==d['stock'][key],key
    assert metric(d['rc'],'vs_prior')==0
print('Dense audit pairs', len(pairs), Counter(k[0] for k in pairs))
for arm in ['stock','rc']:
    items=[d[arm] for d in pairs.values()]
    print(arm, 'columns',sum(int(x['columns']) for x in items))
    for key,count,limit in [('physical','physical_fail',1e-12),('equilibrated','equilibrated_fail',1e-12),('peak','misses',1e-10)]:
        assert all((metric(x,key)>limit)==(int(x[count])>0) for x in items)
        print(key,max(metric(x,key) for x in items),'misses',sum(int(x[count]) for x in items))

def performance(key,group,arms,n):
    data=read(key)
    assert len(data)=={'time':152,'multi':32,'variants':48}[key]
    blocks=defaultdict(list)
    unique=defaultdict(set)
    for row in data:
        assert metric(row,'exit')==0 and metric(row,'wall')>0 and metric(row,'vs_prior')==0
        blocks[row['case'],row['arm']].append(row)
        unique[row['case']].add((row['field_sha'],row['scene_sha'],row['mesh']))
    assert all(len(s)==1 for s in unique.values())
    cases=sorted(c for c in unique if group=='all' or c.startswith('big1_')==(group=='scale'))
    assert len(cases)==n
    summary={x['case']:x for x in read(key+'_'+arms[0]+'_medians')}
    assert set(summary)==set(cases)
    for field in ('wall','cpu','solve_s','hmatrix_s','rss_MiB'):
        sums=[]
        for arm in arms:
            values=[]
            for c in cases:
                rs=blocks[c,arm]
                assert len(rs)>=2 and len(rs)==int(summary[c][arm+'_count'])
                v=median(metric(x,field) for x in rs)
                assert abs(v-metric(summary[c],arm+'_'+field))<1e-9
                values.append(v)
            sums.append(max(values) if field=='rss_MiB' else sum(values))
        print(key,group,field,dict(zip(arms,[round(v,3) for v in sums])),
              'last vs first %.3f%%'%(100*(sums[-1]/sums[0]-1)))
performance('time','panel',['rc1','stock','rc'],16)
performance('time','scale',['stock','rc'],4)
performance('variants','all',['stock','wave','rc'],8)
performance('multi','all',['stock','rc'],4)
assert len(read('bistatic'))==8 and len(read('null'))==4
assert all(int(x['dark'])>0 for x in read('null'))
cyl=read('cylinders')
assert len(cyl)==9
for channel in ('vv','hh'):
    errors=[metric(next(x for x in cyl if x['arm']=='rc' and x['case']==case),channel) for case in ('cyl192','cyl384','cyl768')]
    assert all(a>b for a,b in zip(errors,errors[1:]))
print('Inventory and numerical summaries verified')
for name in ['time','variants','multi']:
    parity=defaultdict(set)
    for r in read(name):
        parity[r['case']].add(tuple(r[k] for k in ('max_rank','coefficients','retained_sum_MiB','rhs')))
    assert all(len(u)==1 for u in parity.values())
assert len(read('compatibility'))==6 and worst(read('compatibility'),'vs_dense')<1e-10
assert worst(read('bistatic'),'peak')<1e-10
assert worst(read('null'),'max_dark')<1.75e-11
suite=(base/'suite.txt').read_text()
assert 'Ran 194 tests' in suite and suite.rstrip().endswith('OK')
print('Rank, storage, physical probes and unit summary verified')
