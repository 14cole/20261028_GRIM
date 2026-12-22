"""One untraced solve through 0068's driver, any built engine; appends one row."""
import sys,time,json
eng,case,ghz,out,rep,pol,gb=sys.argv[1:8];t0=time.perf_counter();label=f'{eng}-{case}-{ghz}-{pol}-{rep}'
sys.argv=['q/drive.py',eng,case,ghz,out,label,pol,'1',gb,'global'];sys.path.insert(0,'extra');sys.path.insert(0,'q')
src=open('q/drive.py').read().replace("assert root in ('stock','shared')","").replace("root=='shared'","root.startswith('shared')")
exec(compile(src,'q/drive.py','exec'))
row=dict(engine=eng,key=f'{case}:{ghz}:{pol}:{gb}',rep=int(rep),n=doc['n'],backend=doc['backend'],solve=doc['seconds'],process=time.perf_counter()-t0,peak=doc['peak'],cond=doc['condition'],fields=doc['fields'],stages=doc['stages'],MiB=sum(p['retained_bytes'] or 0 for p in doc['parts'])/2**20)
open(out+'/rows.jsonl','a').write(json.dumps(row)+'\n');print(row['key'],eng,rep,round(row['solve'],1),round(doc['stages'].get('condition_estimation',0),2))
