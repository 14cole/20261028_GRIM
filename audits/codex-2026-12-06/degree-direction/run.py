"""Run the complete job under Automatic, conditional same-mesh Dense control for a counterexample."""
import json
from pathlib import Path
import subprocess
import sys
here = Path(__file__).resolve().parent
root = here.parents[2]
kind, angle, frequency = sys.argv[1:]
output = Path("results").resolve()
output.mkdir(exist_ok=True)
geo = output/'case.geo'
run = lambda cmd: subprocess.run([sys.executable, *map(str, cmd)], check=True)
run([here/'shape.py', kind, angle, geo])
def job(mode):
    prefix = str(output/mode)
    run([here/'measure.py', prefix, sys.executable, here/'observe.py', here/'cert.py', root, geo, frequency, prefix, '--budget','13','--mode',mode])
    return json.loads(Path(prefix + '.json').read_text())
rec = job('automatic')
events = [json.loads(line) for line in (output/'automatic.events.jsonl').read_text().splitlines()]
steps = (rec.get('adaptive') or {}).get('steps', [])
counter = any(row['event']=='channel_fail' and row['exception']=='HierarchicalProbeStall' and row['degree']==2 for row in events)
counter &= any(a['polynomial_degree']==2 and a['backend']=='dense' and b['polynomial_degree']==3 and b['backend']=='compressed' and a['panels']==b['panels'] for a,b in zip(steps,steps[1:]))
if counter:
    print('Physical P2 stall and P3 Compressed success; measuring the all-Dense reference',flush=True)
    job('dense')
