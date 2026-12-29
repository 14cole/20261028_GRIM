import csv,json
from pathlib import Path
def read(p):
 with open(p+'.csv') as f:return list(csv.DictReader(f))
def make():
 labels={'rocket':'Example rocket','four':'Four fins','cup':'Tail recess','fore':'Forward port','aft':'Aft port'}
 def compact(*v):
  return [round(float(x),7) if x is not None else None for x in v]
 def start(k,r):
  return [k+'  ·  '+r['GHz']+' GHz',r['el'],r['pol'],int(r['az']),int(r['stable'] if 'stable' in r else r['screened']),0]
 levels=read('levels')
 results=[]
 for model in ['rocket','four','cup']:
  for x,y in zip([r for r in levels if r['model']==model and r['method']=='PO'],[r for r in levels if r['model']==model and r['method']=='Hybrid'],strict=True):
   assert all(x[k]==y[k] for k in ['el','az','pol','reference_dBsm','screened','GHz'])
   results.append(start(labels[model],x)+compact(x['reference_dBsm'],x['residual_dB'],x['ref_depth'],None,x['result_dBsm'],y['result_dBsm']))
 if Path('waterline.csv').exists():
  w=read('waterline')
  for x,y in zip(w[:1080],w[1080:],strict=True):
   assert x['az']==y['az'] and x['pol']==y['pol']
   results.append(start('Waterline 360°',x)+compact(x['reference_dBsm'],x['residual_dB'],x['ref_depth'],None,x['result_dBsm'],y['result_dBsm']))
 for r in read('agreement'):
  results.append(start(labels[r['A']]+' → '+labels[r['B']],r)+compact(r['ref_change'],r['residual'],r['depth_A'],r['depth_B'],r['PO_change'],r['hybrid_change']))
 Path('Look_review.html').write_text(Path('template.html').read_text().replace('RECORDS_HERE',json.dumps(results,separators=(',',':'))))
 print('Viewer rows',len(results))
if __name__=='__main__':make()
