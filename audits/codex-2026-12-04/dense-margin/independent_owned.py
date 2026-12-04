"""Independent arithmetic against stored product decisions and external RSS samples."""
import csv,gzip,json,sys
from pathlib import Path
root=Path(__file__).resolve().parent
G=2**30
key=sys.argv[1] if len(sys.argv)>1 else 'owned'
out={}
for folder in (root/key).glob(key+'-*'):
 if not (folder/'case.events.jsonl').exists():continue
 events=[json.loads(x) for x in (folder/'case.events.jsonl').read_text().splitlines()]
 with gzip.open(folder/'case.rss.csv.gz','rt') as f:
    samples=[(int(r['t']),int(r['root']),int(r['tree'])) for r in csv.DictReader(f)]
 assemblies=[]
 for e in events:
  if e['event']=='start':start=e
  elif e['event']=='end':
   linked=[z for z in events if start['t']<=z['t']<=e['t'] and z['event'] in ('matrix_guard_admitted','matrix_guard_refused')]
   if not linked:continue
   scope=linked[0]['ledger']
   assert not scope['shared_process'], 'shared process requires separate attribution'
   base=scope['baseline_rss']/G
   credit=min(scope['priced_baseline']/G,base)
   roots=[n/G for t,n,_ in samples if start['t']<=t<=e['t']]
   trees=[n/G for t,_,n in samples if start['t']<=t<=e['t']]
   decisions=[]
   for item in linked:
    x=item['ledger']
    assert x['worker_physical_commit_gib']==[0.,0.]
    assert x['context'] in ('New Dense recovery matrix allocation','New regional Dense recovery matrix allocation')
    new=item['bytes']/G
    delta=x['process_sample'][0]/G-base
    expected_from_rss=new+credit+max(0.,delta)
    decision=x['owned_plus_new_gib']
    decisions.append(dict(result=item['event'],new_gib=new,raw_root_at_check=item['rss']/G,
      sampled_root=x['process_sample'][0]/G,baseline=base,priced_baseline=credit,
      owned_rss_plus_new=expected_from_rss,ledger_owned_plus_new=decision,
      charged_beyond_owned_rss_gib=decision-expected_from_rss,
      available_for_increment=x['additional_allowed_gib'],stable_ceiling=x['ceiling_gib']))
   assemblies.append(dict(degree=e['degree'],family=e['family'],channel=e['pol'],
      external_raw_tree_peak=max(trees), external_owned_rss_peak=credit+max(0,max(roots)-base),decisions=decisions))
 out[folder.name]=assemblies
(root/('independent-'+key+'.json')).write_text(json.dumps(out,indent=2))
for k,v in out.items():
 print(k)
 for r in v:
  print(r['family'],r['degree'],r['channel'],round(r['external_raw_tree_peak'],5),round(r['external_owned_rss_peak'],5),[(p['result'],round(p['ledger_owned_plus_new'],5),round(p['owned_rss_plus_new'],5)) for p in r['decisions']])
