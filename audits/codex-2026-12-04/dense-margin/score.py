import csv
import gzip
import json
import sys
from pathlib import Path
import numpy as np

out, ref = map(Path,sys.argv[1:])
def load(suffix): return json.loads(out.with_suffix(suffix).read_text())
job=load(".json")
events=[json.loads(line) for line in out.with_suffix(".events.jsonl").read_text().splitlines()]
with gzip.open(out.with_suffix(".rss.csv.gz"),"rt") as stream:
    samples=[(int(d['t']),int(d['tree'])) for d in csv.DictReader(stream)]
G=2**30
intervals=[]
start=None
for e in events:
    if e['event']=='start':
        start=e
    elif e['event']=='end':
        assert start is not None and e['mode']==start['mode']
        peak=max([r for t,r in samples if start['t']<=t<=e['t']]+[start['rss'],e['rss']])
        intervals.append(dict(mode=e['mode'],degree=e['degree'],pol=e['pol'],family=e['family'],threads=e['threads'],
                              peak_gib=peak/G, start_gib=start['rss']/G,end_gib=e['rss']/G,
                              seconds=(e['t']-start['t'])/1e9,failed=any(x['event']=='failure' and start['t']<=x['t']<=e['t'] for x in events)))
        start=None
plan=json.loads((out.parent/'forecast.json').read_text())
cube=plan['coarsening8_p3']
peak_bytes=max(e['hwm'] for e in events)
tree=load(".external.json")
s=dict(grant=job['budget'],cube_peak_gib=cube['candidates']['dense']['peak_gb'],initial_request_order=[plan['request']['selected']]+plan['request']['retry_order'],
       cube_admission=cube['ranking'],full_peak_tree_gib=tree['peak_tree_bytes']/G,root_ru_maxrss_gib=peak_bytes/G,
       outcome=job['outcome'],message=job.get('message'),wall=tree['seconds'],quality=job.get('quality_gate'),
       certified=job.get('mesh_convergence_certified'),intervals=intervals,
       retries=[x[1] for x in job['progress'] if 'retry' in x[1].lower() or 'repric' in x[1].lower()],
       mesh_hashes=[e['sha256'] for e in events if e['event']=='mesh'])
if job['outcome']=='published':
    with np.load(out.with_suffix('.npz')) as f,np.load(ref) as r:
        s.update(errors={k:float(np.max(np.abs(f[k]-r[k]))/np.max(np.abs(r[k]))) for k in r.files})
out.with_suffix(".summary.json").write_text(json.dumps(s,indent=2))
print(json.dumps({k:v for k,v in s.items() if k not in ('intervals','mesh_hashes')},indent=2))
