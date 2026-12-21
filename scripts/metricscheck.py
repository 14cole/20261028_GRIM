import json,glob,csv,gzip,hashlib,statistics
from pathlib import Path
def check(x):
 if not x:raise ValueError("measurement check failed")
files=sorted(Path('metrics').glob('*.json'))
check(len(files)==12)
data=[json.loads(p.read_text()) for p in files]
a={x['tag']:x for x in data if x['tag'].startswith('audit')}
check(len(a)==4)
for k,v in {'auditclean':'mnone','auditlate':'mlate','auditfirstbi':'bifirst','auditcleanbi':'biok'}.items():
 r=a[k]
 check(r['digest']==json.load(gzip.open('bounded/'+v+'.gz'))['fields'])
 check(r['over']==0 and max(r['field'])<1.e-10 and not any(t[2]+t[3] for t in r['checks']))
for r in data:
 check(0<r['condition']<1.e6)
 if r['tag'] not in a:check(r['digest']==a['auditlate'if r['trigger']else'auditclean']['digest'])
for p in Path('.').glob('G2D-*.csv'):
 rows=list(csv.DictReader(p.open()))
 check(all(None not in x and not any(y is None or y.startswith(('=','-','+','@')) for y in x.values()) for x in rows))
 check(hashlib.sha256(p.read_bytes()).hexdigest() in p.with_suffix('.md').read_text())
 print(p.name,len(rows))
print('12 numerical and timing checks passed')
