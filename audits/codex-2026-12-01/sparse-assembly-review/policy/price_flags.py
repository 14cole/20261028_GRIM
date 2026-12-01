"""Independent query-entry price of exhaustive examination of each flagged list."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
def amount(name,stock,rows):
    found=[r for r in rows if r['estimate']>.5]; screen=sum(r['m']*32 for r in rows)
    gross=sum(r['m']*r['w'] for r in found)
    # Screening queried all rows at 32 columns. Optional caching could avoid these duplicate entries.
    retrievable=sum(r['m']*32 for r in found)
    return dict(name=name,shipping_entries=stock,flagged=[r['cluster'] for r in found],screen=screen,gross_confirmation=gross,already_sampled=retrievable,
        screen_percent=100*screen/stock,extra_gross_percent=100*gross/stock,total_gross_percent=100*(screen+gross)/stock,total_if_reuse=100*(screen+gross-retrievable)/stock)
rows=[]
for f in sorted((root/'results').glob('*.screen.json')):
    j=json.loads(f.read_text());table=[dict(m=r['m'],w=r['w'],cluster=r['cluster'],estimate=max(r['gates']['32']['extrapolated'])) for r in j['lists']]
    rows.append(amount(f.stem,j['shipping_coefficients'],table))
auto=root.parent/'automatic/results'
coefs={str(x['unknowns']):x['evaluated'] for x in json.loads((auto/'shipping-operators.json').read_text())}
for f in sorted(auto.glob('prospective-*.json')):
    table=[dict(m=r['m'],w=r['w'],cluster=r['cluster'],estimate=max(v[1] for v in r['statistics'])) for r in json.loads(f.read_text()) if r['k']==32]
    rows.append(amount('automatic-'+f.stem,coefs[f.stem.split('-')[-1]],table))
(root/'results/price_flags.json').write_text(json.dumps(rows,indent=2)+'\n')
for r in rows:print(r['name'],r['flagged'],r['screen_percent'],r['extra_gross_percent'],r['total_gross_percent'],r['total_if_reuse'])
