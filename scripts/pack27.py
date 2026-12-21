"""Check the complete probe trace before reducing it to the compact scorecard."""
import gzip,json,hashlib,csv
from pathlib import Path
def load(dir,name):
 return json.load(gzip.open(Path(dir)/(name+'.gz')))
def fmt(x):return format(x,'.10g') if type(x)==float else x
def need(cond,label):
 if not cond:raise ValueError(label)
records=[]
for folder in ['.','bounded']:
  cases={k.stem:load(folder,k.stem) for k in Path(folder).glob('*.gz') if not k.name.endswith('json.gz')}
  for name in ['mnone','mfirst','mlate','mlast','guarded','guardlast','firstthen','jump','twice','biok','bifirst','bilast','biskip','bitwice','interrupted','intact','resumed','hot','regenerated','partialstream','deskmono']:
    q=cases[name];s=q['saved'];iserr=bool(q['error'])
    failed=name in ['guarded','guardlast','jump','twice','bilast','biskip','bitwice','interrupted','partialstream'] or name=='firstthen' and folder=='bounded'
    need(iserr==failed,(name,q['error']))
    if iserr:
       need(s==([1.01] if name in ('partialstream','interrupted')else []),name)
       need(q.get('published',0)==(40 if name=='partialstream' else 0),name)
       if name in ('bilast','partialstream') or folder=='bounded' and name in ('biskip','bitwice'):
          need('Discard this cut' in q['error'],name)
    else:
       need(q['gate'] and len(q['fields'])==64 and s,name)
       if folder=='bounded':
          old=load('.',name)
          need([old[i]for i in ('fields','order')]==[q[i]for i in ('fields','order')],name)
    if name in ('biok','bifirst','biskip','bitwice','bilast','partialstream'):
       lengths={'biok':[40,40],'bifirst':[40,40],'biskip':[40,13],'bitwice':[40,13],'bilast':[40,39],'partialstream':[40,40,40,13]}[name]
       need(q['delivered']==[[c,j]for c,n in enumerate(lengths)for j in range(n)],name)
    if name in ('mfirst','mlate','mlast'):need(q['fields']==cases['mfirst']['fields'],name)
    if name in ('intact','resumed','regenerated','hot'):
       need(q['seen']==dict(intact=[0,1,2],resumed=[1,2],regenerated=[1],hot=[])[name],name)
       for prop in ['order','fields','checkpoint','replay_records']:need(q[prop]==cases['intact'][prop],(name,prop))
       need(q['count']==240 and q['replay_records'][1][1].get('generation_replayed_columns')==26,name)
    if name=='partialstream':
       need(q['partial'] and q['snapshot']==q['committed'][0] and q['seen']==[0,1],name)
    if name=='deskmono':
       need(q['published']==2 and q['fields']==q['snapshot']['fields'] and q['order']==q['snapshot']['order'],name)
    records.append(dict(tree='kit'if folder=='.'else folder,case=name,bi=q['bi'],trigger=q['target'],fault=q['cause'],calls=len(q['calls']),delivered=len(q['delivered']),transitions=' '.join(str(j[3])+'-'+str(j[4])for j in q['changes']),replayed=max([a.get('generation_replayed_columns',0)for a in q['events']]+[0]),stop=q.get('error_class',''),discard='Discard this cut'in(q.get('error') or ''),solved_indices=' '.join(map(str,q['seen'])),saved_ghz=' '.join(map(str,s)),exported_files=q.get('published',''),returned_samples=q.get('count',''),gate=q.get('gate',''),fields=q.get('fields',''),order_sha256=q.get('order','')))
print('probe checks',len(records))
table=Path('G2D-0027-v001-integrity.csv')
with table.open('w',newline='')as f:
 w=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n');w.writeheader();w.writerows(records)
print(hashlib.sha256(table.read_bytes()).hexdigest())
