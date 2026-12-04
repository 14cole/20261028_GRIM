"""Read every external sample and the scalar stage markers stored by the hosted runs."""
from pathlib import Path
import csv
import gzip
import json
import argparse
import numpy as np

root=Path(__file__).absolute().parent
parser=argparse.ArgumentParser(); parser.add_argument('data',nargs='?', default='results'); opt=parser.parse_args(); data=root/opt.data
study=root/'work/audits/codex-2026-12-04/dense-margin'
expected=json.loads((study/'reference.mesh.jsonl').read_text().splitlines()[-1])['sha256']
output={}
for folder in sorted(data.iterdir()):
  def read(name):return json.loads((folder/name).read_text())
  if not (folder/'case.summary.json').exists():continue
  job, summary=read('case.json'),read('case.summary.json')
  G=2**30
  events=[json.loads(x) for x in (folder/'case.events.jsonl').read_text().splitlines()]
  with gzip.open(folder/'case.rss.csv.gz','rt') as s:
    samples=[(int(x['t']),int(x['tree'])) for x in csv.DictReader(s)]
  assert samples==sorted(samples)
  sample_peak=max(samples, key=lambda x:x[1])
  phases=[]
  for event in events:
    if event['event']=='start':begin=event
    elif event['event']=='end':
      live=[x for x in events if begin['t']<=x['t']<=event['t']]
      qual=next((x for x in live if x['event']=='mesh'),{})
      peak=max([(t,n) for t,n in samples if begin['t']<=t<=event['t']] +
               [(begin['t'],begin['rss']),(event['t'],event['rss'])],key=lambda x:x[1])
      prior=max((x for x in live if x['t']<=peak[0]),key=lambda x:x['t'])
      after=min((x for x in live if x['t']>=peak[0]),key=lambda x:x['t'],default=event)
      phases.append(dict(degree=begin['degree'],family=begin['family'],mode=begin['mode'],polarization=begin['pol'],mesh=qual.get('sha256'),nodes=qual.get('nodes'),
                         peak_gib=peak[1]/G,high_water_raised=event['hwm']>begin['hwm'],
                         spans_global_external_peak=begin['t']<=sample_peak[0]<=event['t'],before_peak=prior['event'],after_peak=after['event'],
                         disk=[dict(when=x['event'],rss=x['rss']/G,angle_batch=x['plan'].get('angle_batch_size'),plan_gib=x['plan'].get('peak_bytes',0)/G)
                               for x in live if x['event'] in ['spool_enter','spool_leave']],
                         failures=[x['message'] for x in live if x['event'] in ['failure','spool_refusal']]))
  refmatch=bool(phases and phases[-1]['mesh']==expected)
  err={}
  if job['outcome']=='published' and refmatch:
    with np.load(study/'reference.npz') as r,np.load(folder/'case.npz') as x:
      for k in r.files:
        assert x[k].shape==r[k].shape==(180,)
        err[k]=float(np.max(np.abs(x[k]-r[k]))/np.max(np.abs(r[k])))
  actual_retry=[]
  for step in job.get('adaptive',{}).get('steps',[]):
    if step.get('dense_retry'):actual_retry.append(dict(degree=step['polynomial_degree'],receipt=step['dense_retry']))
  out={k:summary[k] for k in ('grant','cube_peak_gib','initial_request_order','full_peak_tree_gib','root_ru_maxrss_gib','outcome','quality','certified','wall')}
  out.update(denial=job.get('message'),over_grant_external_gib=sample_peak[1]/G-job['budget'], matched_original_reference_mesh=refmatch, relative_error=err,
             peak_stage=[(x['mode'],x['degree'],x['polarization']) for x in phases if x['spans_global_external_peak']],
             source_diagnostics=job.get('diagnostics',{}), product_retry_attempts=actual_retry,phases=phases)
  output[folder.name]=out
(root/(opt.data+'-score.json')).write_text(json.dumps(output,indent=2))
for k,v in output.items():
    print(k, {i:v[i] for i in ['outcome','cube_peak_gib','full_peak_tree_gib','root_ru_maxrss_gib','peak_stage','matched_original_reference_mesh','relative_error','wall']})
