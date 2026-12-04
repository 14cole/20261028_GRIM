"""Summarize the actual solver attempts, physical regions and RSS from the archived files."""
import json
from pathlib import Path
p=Path(__file__).resolve().parent/'results'
j=json.loads((p/'mixed15_6.json').read_text())
e=[json.loads(line) for line in (p/'mixed15_6.events.jsonl').read_text().splitlines()]
ext=json.loads((p/'mixed15_6.external.json').read_text())
reg={}
for x in e:
    if x['event']=='layout':
        reg[str(x['dofs'])]=dict(interfaces=x['interfaces'],materials=x['regions'])
d=dict(
    outcome=j['outcome'],error=j.get('message'),quality=j.get('quality_gate'),certified=j.get('mesh_convergence_certified'),
    panels=j.get('panel_count'),nodes=j.get('linear_node_count'),degree=j.get('polynomial_degree'),
    elapsed=ext['seconds'],peak_gib=ext['peak_tree_bytes']/2**30,certification=j.get('mesh_convergence'),
    condition=j.get('condition_est_max'),residual=j.get('residual_norm_max'),layouts=reg,
    attempts=[x for x in e if x['event'] in ('channel_fail','guard_enter','guard_pass','guard_raised')],
    per_mesh=[dict(degree=s['polynomial_degree'],backend=s['backend'],recovery=s.get('dense_retry'),previous=s.get('failed_backends')) for s in (j.get('adaptive') or {}).get('steps',[])])
print(json.dumps(d,indent=2))
