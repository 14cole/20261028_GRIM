from pathlib import Path
import csv
def read(k):
 with open(k+'.csv') as f:return list(csv.DictReader(f))
data=read('looks')
for row in read('summary'):
 case,method=row['case'],row['method']
 if method=='single':continue
 q=[r for r in data if r['case']==case and r['method']==method]
 assert len(q)==int(row['samples'])
 for r in q:
  assert abs(float(r['test_dBsm'])-float(r['single_dBsm'])-float(r['delta_dB']))<1e-8
  assert int(r['over3'])==int(abs(float(r['delta_dB']))>3)
  assert float(r['single_depth_dB'])>=0 and float(r['test_depth_dB'])>=0
 assert sum(int(r['over3']) for r in q)==sum(int(row['over3'+p]) for p in ('VV','HH','VH'))
 worst=max(q,key=lambda r:abs(float(r['delta_dB'])))
 print(case,method,'cpu',round(float(row['cpu_s']),2),'identical',row['identical'],'max <100 below peak',max(abs(float(r['delta_dB'])) for r in q if float(r['single_depth_dB'])<100),'worst',*[worst[tag] for tag in 'az el GHz pol single_dBsm delta_dB single_depth_dB'.split()])
 print('over3 by pol',*[row['over3'+p] for p in ('VV','HH','VH')])
print('rows checked',len(data))
with open('over3.csv','w') as g:
 w=csv.DictWriter(g,fieldnames=data[0].keys());w.writeheader()
 w.writerows(r for r in data if int(r['over3']))
