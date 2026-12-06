"""Describe backend choices; fields are TE=VV and TM=HH."""
import json
import sys
from pathlib import Path

runs = Path(sys.argv[1])
for path in sorted(runs.glob('*/automatic.json')):
    case = path.parent
    job = json.loads(path.read_text())
    wall = json.loads((case / 'automatic.external.json').read_text())
    report = []
    for step in ((job.get('adaptive') or {}).get('steps') or []):
        failed = [(f['backend'], f['reason'].split('. ')[0]) for f in step.get('failed_backends') or []]
        report.append((step['polynomial_degree'], step['panels'],step['nodes'],step['backend'], failed))
    print(case.name, job['outcome'], job.get('mesh_convergence_certified'), round(wall['seconds'],2), round(wall['peak_tree_bytes']/2**30,4), report)
    trace = case/'automatic.events.jsonl'
    if trace.exists():
        events = [json.loads(line) for line in trace.read_text().splitlines()]
        print('  meshes:', sorted({(r['panels'],r['digest']) for r in events if r['event']=='mesh'}))
        print('  errors:', [(e['degree'],e['pol'],e['exception']) for e in events if e['event']=='channel_fail'])
    if (case/'dense.npz').exists():
        import numpy as np
        with np.load(case/'dense.npz') as ref,np.load(case/'automatic.npz') as candidate:
            print('  relative peak errors:',{k:np.max(abs(candidate[k]-ref[k]))/np.max(abs(ref[k])) for k in ref.files})
