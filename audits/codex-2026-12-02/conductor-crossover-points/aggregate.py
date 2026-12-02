"""Aggregate the two on-runner scalar artifacts and check the underlying run count."""
from pathlib import Path
import json,statistics,sys,hashlib

base=Path(sys.argv[1])
lambda_m=299792458./2e9
output={'workloads':{},'sources':{},'max_relative_error':0.,'max_residual':0.}
for p in sorted(base.glob('*/summary.json')):
 d=json.loads(p.read_text())
 cores=d['host']['requested_cpus']
 output['sources'][str(cores)]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'host':d['host']}
 assert len(d['pairs'])==6 and d['host']['product']=='043e9c8ad97cc63ad45bbcf2dc9612b05ff69bd0'
 for n in (4000,5000,8000):
  rows=sorted((r for r in d['pairs'] if r['size']==n),key=lambda r:r['round'])
  assert len(rows)==2 and rows[0]['order']==list(reversed(rows[1]['order']))
  table={}
  for mode in ('dense','compressed'):
   records=[r['records'][mode] for r in rows]
   t=[r['solve_seconds'] for r in records]
   wall=[r['process_to_fields_seconds'] for r in records]
   mem=[r['rss_mib'] for r in records]
   actual=[(r['assembly_threads'],r['blas_pool_threads']) for r in records]
   assert actual[0]==actual[1] and all(r['quality_pass'] for r in records)
   table[mode]=dict(solve_seconds=t,wall_through_fields=wall,peak_rss_mib=mem,actual_team=actual[0])
   output['max_residual']=max(output['max_residual'],*map(lambda r:r['residual'],records))
  denses,compresseds=table['dense'],table['compressed']
  table['rounds']=[r['order'] for r in rows]
  table['dense_over_compressed']=[x/y for x,y in zip(denses['solve_seconds'],compresseds['solve_seconds'])]
  table['elapsed_reduction_percent']=100*(1-sum(compresseds['solve_seconds'])/sum(denses['solve_seconds']))
  table['process_reduction_percent']=100*(1-sum(compresseds['wall_through_fields'])/sum(denses['wall_through_fields']))
  table['rss_reduction_percent']=100*(1-sum(compresseds['peak_rss_mib'])/sum(denses['peak_rss_mib']))
  table['errors']=[r['max_normalized_field_error'] for r in rows]
  output['max_relative_error']=max(output['max_relative_error'],*[max(v.values()) for v in table['errors']])
  output['workloads'].setdefault(str(cores),{})[str(n)]=table
print(json.dumps(output,indent=2))
