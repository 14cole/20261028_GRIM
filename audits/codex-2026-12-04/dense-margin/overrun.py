"""Locate every attempt and grant crossing in the default-storage 4.95 GiB job."""
import csv, gzip, json
from pathlib import Path
directory=Path(__file__).resolve().parent
folder=directory/'results/grant-4.95'
j=json.loads((folder/'case.json').read_text());G=2**30
events=list(map(json.loads,(folder/'case.events.jsonl').read_text().splitlines()))
with gzip.open(folder/'case.rss.csv.gz','rt') as source:
    samples=[(int(x['t']),int(x['tree'])) for x in csv.DictReader(source)]
assert not any('Dense retry on mesh' in message for _,message in j['progress'])
records=[]
def receipts(node):
    if isinstance(node,dict):
        if 'dense_retry' in node: yield node['dense_retry']
        for v in node.values():yield from receipts(v)
    elif isinstance(node,list):
        for v in node:yield from receipts(v)
assert not list(receipts(j['diagnostics']))
for e in events:
 if e['event']=='start':start=e;continue
 if e['event']!='end':continue
 live=[x for x in events if start['t']<=x['t']<=e['t']]
 ss=[(t,n/G) for t,n in samples if start['t']<=t<=e['t']]
 enter=next((x for x in live if x['event']=='spool_enter'),None)
 leave=next((x for x in live if x['event']=='spool_leave'),None)
 refuse=any(x['event']=='spool_refusal' for x in live)
 fail=next((x['message'] for x in live if x['event']=='failure'),None)
 plan=next((x for x in live if x['event']=='plan'),None)
 crossings=[(t,n) for t,n in ss if n>4.95]
 span=None if not crossings else (crossings[0][0]-start['t'])/1e9
 delta=None if enter is None or not crossings else (enter['t']-crossings[0][0])/1e9
 def fmt(v): return '–' if v is None else f'{v:.3f}'
 prior=None if enter is None else max(n for t,n in ss if t<=enter['t'])
 records.append(dict(index=len(records)+1,family=e['family'],degree=e['degree'],mode=e['mode'],
   pol=e['pol'],seconds=(e['t']-start['t'])/1e9,entry=start['rss']/G,
   initial_plan=plan['plan']['peak_bytes']/G if plan else None,peak=max(n for t,n in ss),
   pre_spool_peak=prior,spool_entry=enter['rss']/G if enter else None,spool_refused=refuse,
   spool_final_width=leave['plan']['angle_batch_size'] if leave else None,
   crossed_after_seconds=span,lead_on_spool_seconds=delta,failure=fail,dense_reprice_admitted=False))
table=['| Pass | Mesh family | Degree | Backend/channel | Seconds | Entry RSS | Dense quote | Peak RSS | Max RSS before spool | Spool entry RSS | Outcome |',
       '|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|']
for r in records:
 reason='GMRES cap' if r['mode']=='compressed' and r['failure'] else 'spool refused' if r['spool_refused'] else f"spooled, width {r['spool_final_width']}" if r['spool_final_width'] else 'completed'
 table.append('| '+' | '.join(str(v) for v in (r['index'],r['family'],r['degree'],r['mode']+' '+r['pol'],round(r['seconds'],1),
               fmt(r['entry']),fmt(r['initial_plan']),fmt(r['peak']),fmt(r['pre_spool_peak']),fmt(r['spool_entry']),reason))+' |')
(directory/'OVERRUN_STAGES.json').write_text(json.dumps(records,indent=2)+'\n')
print('\n'.join(table))
for r in records:
 if r['crossed_after_seconds'] is not None:
  print(r['index'],f"{r['lead_on_spool_seconds']:.3f} s lead")
