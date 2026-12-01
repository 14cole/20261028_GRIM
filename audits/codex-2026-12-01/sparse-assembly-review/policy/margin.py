"""Post-hoc 0.5 screening threshold; actual failure still means fresh/full error above 1."""
import json
from pathlib import Path
root=Path(__file__).resolve().parent
results=[]
for f in sorted((root/'results').glob('*.screen.json')):
    d=json.loads(f.read_text())
    for width in ('8','32'):
        actual=set(r['cluster'] for r in d['lists'] if max(r['truth'])>1)
        flagged=set(r['cluster'] for r in d['lists'] if max(r['gates'][width]['extrapolated'])>.5)
        results.append(dict(case=f.stem,width=width,actual=sorted(actual),missed=sorted(actual-flagged),false=sorted(flagged-actual),flagged=sorted(flagged)))
        print(f.stem,width,'true',sorted(actual),'missed',sorted(actual-flagged),'false',sorted(flagged-actual))
(root/'results/margin.json').write_text(json.dumps(results,indent=1)+'\n')
