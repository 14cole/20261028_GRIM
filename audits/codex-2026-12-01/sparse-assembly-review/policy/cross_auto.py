"""Independently score the Automatic hold-out fields of the all-row/few-column screen."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('automatic',type=Path)
base=p.parse_args().automatic/'results';root=Path(__file__).resolve().parent
shipping={x['unknowns']:x['evaluated'] for x in json.loads((base/'shipping-operators.json').read_text())}
truth={x['unknowns']:x['complete_far']['blocks'] for x in json.loads((base/'nested-operators.json').read_text())}
rows=[]
for f in sorted(base.glob('prospective-*.json')):
    n=int(f.stem.split('-')[1]);d=json.loads(f.read_text())
    # max_error is indexed by polarization, then physical/dimensionless coordinate system.
    bad=sorted(x['cluster'] for x in truth[n] if max(v[0] for v in x['max_error'])>1e-11)
    for width in (8,32):
        given=[r for r in d if r['k']==width];assert len(given)==len(truth[n])
        flagged=[sorted(r['cluster'] for r in given if max(v[j] for v in r['statistics'])>1) for j in range(2)]
        count=sum(r['m']*width for r in given)
        item=dict(unknowns=n,lists=len(given),width=width,bad=bad,partial=flagged[0],extrapolated=flagged[1],entries=count,fraction=count/shipping[n],ratios={str(r['cluster']):r['statistics'] for r in given if r['cluster'] in bad})
        rows.append(item);print(n,width,count,round(item['fraction']*100,2),bad,flagged)
(root/'results/auto_screen.json').write_text(json.dumps(rows,indent=2)+'\n')
