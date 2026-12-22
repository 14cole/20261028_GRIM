from pathlib import Path
import re, csv, json
out=Path('q/results')
def save(name,rows):
    with (out/(name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def load(p):return json.loads(p.read_bytes())
def compare(row,base,k):return max(abs(a-b)for a,b in zip(row[k],base[k],strict=True))
phy=[]
darks=[]
tests=[]
for folder in ['native','guard']:
    for f in sorted(Path('data/phy-'+folder).glob('*-both.json')):
        r=load(f)
        k=f.stem[:-5]
        ref=load(Path('data/phy',k+'-ref.json'))
        assert r['n']==ref['n'] and ref['backend']=='cpu'
        props=dict(case=k,arm=folder,n=r['n'],backend=r['backend'],**r['vs_ref'])
        for field in ('reciprocity','scatter_extinction_min','scatter_extinction_max'):
            for a,p in enumerate(('VV','HH')):
                props[field+'_'+p]=r[field][a]
                props['reference_'+field+'_'+p]=ref[field][a]
            props['delta_'+field]=compare(r,ref,field)
        phy.append(props)
    for f in sorted(Path('data/deep-'+folder).glob('null-*-both-compressed.json')):
        r=load(f)
        assert r['reference']==load(Path('data/deep','null-'+r['case']+'-stock-dense.json'))['digest']
        darks.append(dict(arm=folder,**r))
if phy:save('physics',phy)
if darks:save('nulls',darks)
for arm in ['stock','native','built','guard']:
    p=Path('logs','test-'+arm)
    if p.exists():
        m=re.search(r'Ran (\d+) tests in ([0-9.]+)s\s+OK\s*$',p.read_text())
        if m:tests.append(dict(arm=arm,count=m[1],seconds=m[2],result='OK'))
if tests:save('suite',tests)
records=[json.loads(line)for line in Path('logs/memory').read_text().splitlines()if line.startswith('{')]
assert [r['scenario']for r in records]==['plan','reserve','cancel']
assert records[0]['error']=='MemoryError' and records[1]['returned']=='cpu_compressed' and records[1]['peak']<=1e-10
assert records[2]['error']=='KeyboardInterrupt'
save('resources',[{k:v for k,v in r.items()if k!='reason'}for r in records])
print('physics',len(phy),'nulls',len(darks),'tests',tests)
for arm in ['native','guard']:
    rows=[r for r in phy if r['arm']==arm]
    if rows: print(arm,max(r['peak']for r in rows),max(r['delta_reciprocity']for r in rows),
            max(max(r['delta_scatter_extinction_min'],r['delta_scatter_extinction_max'])for r in rows))
    rows=[r for r in darks if r['arm']==arm]
    if rows:print(arm,'dark',sum(r['dark']for r in rows),sum(r['count'] for r in rows),min(r['minimum']for r in rows),
                *[max(r[key]for r in rows)for key in ('peak','db','phase','max_dark')])
