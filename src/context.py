"""Join historical, pinned audits with matched current fixtures. Timing comparisons stay separate."""
from pathlib import Path
import csv,sys,hashlib
root=Path(sys.argv[1])
all_rows=root/'tables/contrast.csv'
entries=Path(root/'SHA256SUMS.txt').read_text().splitlines()
assert hashlib.sha256(all_rows.read_bytes()).hexdigest()+'  tables/contrast.csv' in entries
def rows(p):
    with p.open() as f:return list(csv.DictReader(f))
def index(rs):
    return {(r['case'],r['arm']):r for r in rs if r['fold']=='audit'}
old=index(rows(all_rows))
now=index(rows(Path('tables/contrast.csv')))
context=[]
for name,arm in sorted(now):
    if arm!='dense' or (name,arm) not in old:continue
    assert now[name,arm]['digest']==old[name,arm]['digest'],name
    for method in ['dense','W','R','I']:
        if (name,method) not in old:continue
        r=old[name,method]
        if (name,method) in now:assert r['digest']==now[name,method]['digest'],(name,method)
        context.append({k:r[k] for k in ('case','arm','digest','n','requests','retained','rank','gates','total_physical','total_eq','total_nphysical','total_neq','vv','hh','over')})
with Path('tables/prior.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(context[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(context)
print('G2D-0022 historical rows',len(context))
import json
p=root/'tables/contrast.json'
assert hashlib.sha256(p.read_bytes()).hexdigest()+'  tables/contrast.json' in entries
refs=sorted((r for r in json.loads(p.read_bytes()) if r['case'] in ['c256','c512','c768'] and r['arm']=='dense'),key=lambda r:r['n'])
assert len(refs)==3 and refs[-1]['digest']==now['c768','dense']['digest']
Path('tables/previous-series.json').write_text(json.dumps([{k:r[k] for k in ('n','case','frequency','core','degree','series','digest')} for r in refs],indent=1)+'\n')
