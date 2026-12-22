"""Read-only replay of compact evidence checks. Run python -I verify.py from this directory."""
from pathlib import Path
import csv,json,hashlib,statistics
from collections import Counter
def check(x):
    if not x:raise ValueError('evidence check failed')
def data(name):
    with open('results/'+name+'.csv',encoding='utf8') as f:return list(csv.DictReader(f))
for manifest in ('SOURCE.sha256','EVIDENCE.sha256'):
    for line in Path(manifest).read_text().splitlines():
        sha,name=line.split('  ',1)
        file=Path(name)
        check(not file.is_symlink() and file.resolve().is_relative_to(Path.cwd().resolve()))
        check(hashlib.sha256(file.read_bytes()).hexdigest()==sha)
audits=data('audits')
batches=data('batch-checks')
check(len(audits)==140 and len(batches)==560 and sum(int(b['columns']) for b in batches)==101080)
cases={r['case'] for r in data('case-percent')}
check(len(cases)==16)
idx={(r['run'],r['case'],r['arm']):r for r in audits}
check(len(idx)==140)
for k,r in idx.items():
    rows=[b for b in batches if (b['run'],b['case'],b['arm'])==k]
    check([int(b['columns']) for b in rows]==[256,105,256,105])
    for metric in ('physical','eq'):
        check(max(float(b[metric]) for b in rows)==float(r[metric]))
        check(sum(int(b[metric+'_misses']) for b in rows)==int(r[metric+'_misses']))
    if k[0]=='raw' and k[1] in cases:
        check(float(r['physical'])<=1e-12 and float(r['eq'])<=1e-12 and max(float(r['vv']),float(r['hh']))<=1e-10)
    check(r['mesh_sha256']==idx[k[:2]+('stock',)]['mesh_sha256'])
miss=Counter((r['run'],r['case'],r['arm']) for r in data('field-misses'))
check(all(miss[k]==int(r['field_misses']) for k,r in idx.items()))
for name,n,expected,base in [('timing',16,47,'stock'),('automatic-timing',8,24,'stock'),('incremental-raw',8,20,'near')]:
    pairs=data(name)
    check(len(pairs)==6*n)
    wins=0
    for row in pairs:
        k=('auto' if name=='automatic-timing' else 'raw',row['case'],row['arm'])
        check(idx[k]['field_sha256']==row.get('fields',row.get('field_sha256')))
    for key in set(t['case'] for t in pairs):
        for i in range(3):
            ab={r['arm']:float(r['wall']) for r in pairs if r['case']==key and int(r['rep'])==i}
            wins+=ab['both']<ab[base]
    check(wins==expected)
    print(name,wins,'of',n*3)
check(len(data('nulls'))==12 and len(data('physics'))==24 and len(data('series'))==15)
print('Verified source and evidence inventories, numerical counts, timings and field identities')
