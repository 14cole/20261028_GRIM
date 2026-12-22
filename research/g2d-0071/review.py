"""Independent arithmetic, directory o at the root of Opus 0060, w at the Windows 0065 root."""
import csv,json,hashlib,math
from pathlib import Path
from collections import defaultdict,Counter
from statistics import median as med

def read(p):
    with open(p,encoding='utf-8-sig',newline='') as h: return list(csv.DictReader(h))
def lines(f):
    return [json.loads(t) for t in Path('o/results',f).read_text().splitlines() if t.strip()]
def pct(base,new):
    return (new/base-1)*100

for g in ('seven','held','far9'):
    tasks=defaultdict(dict)
    for r in lines(g+'.jsonl'):
        k=r.get('key',r.get('case')).split(':')[0]
        assert (r['rep'],r['arm']) not in tasks[k]
        tasks[k][r['rep'],r['arm']]=r
    vals=[]
    for k,d in tasks.items():
        assert len(d)==6
        if k=='blades':
            assert all(v.get('fail') for v in d.values())
            print('blades failures',len(d))
            continue
        base,rev=([d[i,a] for i in (1,2,3)] for a in ['base','rev'])
        assert all(l['N']==r['N'] for l,r in zip(base,rev))
        if g=='far9':
            far=lambda t:t['st']['hmatrix_assembly']-t['fetch']['exact'][0]-t['fetch']['part'][0]
            ratio=med(far(r)/far(l) for l,r in zip(base,rev))
            vals.append(ratio)
            print(k,round(ratio,4))
        else:
            diff=lambda key:pct(med(t[key] for t in base),med(t[key] for t in rev))
            w=diff('wall')
            paired=[pct(l['wall'],r['wall'])for l,r in zip(base,rev)]
            print(g,k,*(round(v,2) for v in (w,med(paired),min(paired),max(paired),diff('peak'),diff('asm'))))
            if k!='disc':vals.append([w,med(paired),diff('peak')])
    if g=='far9':print('above 40%',sum(x>.4 for x in vals))
    else:print(g,'medians',list(map(med,zip(*vals))))
records=[r for r in lines('aud-60.txt') if r['arm']=='rev']
print('audited',len(records),max(max(z['phys'],z['equil']) for r in records for z in r['audit']))

for line in Path('w/SHA256SUMS').read_text().splitlines():
    h,path=line.split(None,1)
    p=Path('w',path)
    assert p.resolve().is_relative_to(Path('w').resolve()) and hashlib.sha256(p.read_bytes()).hexdigest()==h
root=Path('w/results')
def rows(k):return read(root/(k+'.csv'))
runs={r['seq']:r for r in rows('runs')}
claims={(r['seq'],r['pol'],int(r['deg'])):r['criteria'] for r in rows('misses')}
keys=('physical','eq','field')
supplied={}
for r in rows('miss-angles'):
    for k in (*keys,'any'):
        a=set()
        for v in r[k].split():
            x=v.split('-')
            a.update(range(int(x[0]),int(x[-1])+1))
        supplied[r['seq'],r['pol'],k]=a
by=defaultdict(Counter)
observed={}
actual=defaultdict(set)
columns=defaultdict(set)
for p in sorted((root/'angles').glob('*.csv')):
    for r in read(p):
        seq,pol,i=r['seq'],r['pol'],int(r['deg'])
        t=runs[seq]
        assert i not in columns[seq,pol]
        columns[seq,pol].add(i)
        c=by[t['study'],t['threads'],t['arm']]
        c['columns']+=1
        vals=[float(r[k]) for k in keys]
        assert all(math.isfinite(v) and v>=0 for v in vals)
        bad=[k for k,v,limit in zip(keys,vals,[1e-12,1e-12,1e-10]) if v>limit]
        if bad:
            observed[seq,pol,i]='+'.join(bad)
            for k in bad+['any']:
                c[k]+=1
                actual[seq,pol,k].add(i)
        if 'eq' in bad and r['op_eq'] and r['h_eq']:
            o,h=float(r['op_eq']),float(r['h_eq'])
            c['larger_operator' if o>h else 'larger_solve']+=1
            c['op_above']+=o>1e-12
            c['h_above']+=h>1e-12
            c[pol]+=1
assert all(v==set(range(361)) for v in columns.values())
print('Windows',sum(c['columns'] for c in by.values()),'mismatches',sum(observed.get(k)!=v for k,v in claims.items()),len(observed),len(claims))
assert observed==claims and all(actual[k]==v for k,v in supplied.items()) and all(k in supplied for k in actual)
for k,v in sorted(by.items()):print(*k,dict(v))
for r in rows('timing-summary'):
    vals=defaultdict(list)
    metric=r['metric']
    if metric not in ('working_set_peak_B','process_commit_peak_B','solver_s','process_s'):continue
    for t in rows('pairs'):
        if (t['study'],t['threads'])!=(r['study'],r['threads']):continue
        a,b=runs[t['old_seq']],runs[t['new_seq']]
        assert a['case']==b['case']==t['case'] and a['mesh_sha256']==b['mesh_sha256']
        if not a[metric] or not b[metric]:continue
        vals[t['case']].append(pct(float(a[metric]),float(b[metric])))
    change=med(med(v) for v in vals.values())
    print('timing',r['threads'],metric,round(change,3))
    assert abs(change-float(r['median_of_case_paired_pct']))<1e-7
for r in rows('reference-storage'):
    assert float(r['budget_gib'])==6 and int(r['matrix_B'])==16*int(runs[r['seq']]['n'])**2
    if r['storage']=='disk':
        assert r['matrix_B']==r['spool_B'] and r['spool_sha256']==r['matrix_sha256'] and r['offset_restored']=='True'
refusal=json.loads((root/'refusal.json').read_text())
assert refusal['exception']=='MemoryError' and refusal['forecast_gib_displayed']>6
print('verified spool and refusal metadata')
