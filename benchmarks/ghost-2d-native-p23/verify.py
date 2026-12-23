"""Check the evidence with only the standard library. Run beside README.md."""
import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
import sys

root=Path(__file__).resolve().parent
p=root/'q/results'
if (root/'SHA256SUMS').is_file():
    for line in (root/'SHA256SUMS').read_text().splitlines():
        expected,path=line.split('  ',1)
        item=(root/path).resolve()
        assert root in item.parents and hashlib.sha256(item.read_bytes()).hexdigest()==expected,path
def rows(name):
    with (p/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))
def worst(block,col):
    numbers=[float(v[col]) for v in block]
    assert all(math.isfinite(a) for a in numbers)
    return max(numbers)
def checktiming(file):
    data=rows(file)
    arms=defaultdict(list)
    for r in data:
        assert int(r['exit'])==0 and float(r['wall'])>0
        arms[r['case'],r['arm']].append(r)
    for (case,arm),records in arms.items():
        assert len(records)==(3 if file=='time' and not case.startswith(('p2_','p3_')) else 2)
        assert len({r['rep'] for r in records})==len(records)
        assert len({r['scene_sha'] for r in records+arms[case,'stock']})==1
        assert len({r['field_sha'] for r in records})==1
    assert len(data)==(176 if file=='time' else 16)
    assert worst(data,'vs_RC1')<=1e-10
    def m(key,a,f):
        return statistics.median(float(d[f]) for d in arms[key,a])
    def compare(names,variants):
        for field in ['wall','solve_s','hmatrix_s','basis_s','factor_s']:
            costs=[sum(m(k,a,field) for k in names) for a in variants]
            print(field,*(f'{arm} {v:.3f} ({100*(v/costs[0]-1):+.2f}%)' for arm,v in zip(variants,costs)))
        print('Faster cases',sum(m(k,'rc','wall') < m(k,'stock','wall') for k in names),'of',len(names))
        print('Largest peak MiB',*(f'{v} {max(m(k,v,"rss_MiB")for k in names):.1f}' for v in variants))
    keys=sorted(set(r['case'] for r in data))
    if file=='time':
        for which in [('p2_','p3_'),('p2_',),('p3_',)]:
            print('Order',which)
            compare([k for k in keys if k.startswith(which)],['stock','wave','poly','rc'])
        print('P1 controls')
        compare([k for k in keys if not k.startswith(('p2_','p3_'))],['stock','rc'])
    else:
        print('Large controls under load')
        compare(keys,['stock','rc'])
if __name__=='__main__':
    checktiming('time')
    checktiming('scale')
    assert len(rows("threads"))==12 and worst(rows("threads"),"peak_difference_4v1")<=1.e-10
    dense=rows("dense")
    assert len(dense)==32 and worst(dense,"vs_RC1")<=1e-10
    controlled=rows('controlled')
    assert len(controlled)==64 and worst(controlled,'vs_RC1')<=1e-10
    for key,values in [('dense',dense),('controlled',controlled)]:
        for field in ['wall','cpu','operators']:
            print(key,field,[round(sum(statistics.median(float(r[field])for r in values if r['case']==c and r['arm']==a)
                                   for c in {r['case'] for r in values}),3)for a in ['stock','rc']])
    deep=rows("null")
    assert len(deep)==4 and sum(int(r["dark"]) for r in deep)==603
    assert worst(deep,"peak")<=1e-10
    a=rows('audit')
    for arm in ['stock','rc']:
        block=[r for r in a if r['arm']==arm]
        print(arm,len(block),sum(int(r['columns'])for r in block),'columns')
        assert len(block)==67 and {int(r['columns'])for r in block}=={722}
        for field in ['physical','equilibrated','peak','db','phase','vs_RC1_compressed']:
            print(field,worst(block,field))
        for field,limit in [('physical',1e-12),('equilibrated',1e-12),('peak',1e-10)]:
            assert worst(block,field)<=limit
        assert all(not any(int(r[f])for f in ['physical_fail','equilibrated_fail','misses'])for r in block)
    assert len(rows('bistatic'))==8 and worst(rows('bistatic'),'peak')<=1e-10
    for arm in ['dense','stock','rc']:
        for degree in [2,3]:
            values=sorted((int(r['case'].split('_')[1]),float(r['vv']),float(r['hh']))for r in rows('cylinders')
                          if r['arm']==arm and r['case'].startswith('circle'+str(degree)))
            assert len(values)==3
            for x,y in zip(values,values[1:]):
                assert all(3.5<x[j]/y[j]<4.5 for j in (1,2))
    print('Evidence checks passed')
