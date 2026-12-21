"""Score directed resonance trials separately from the original 18 configurations."""
from pathlib import Path
import json,csv
from report import table
results=[json.loads(path.read_text()) for path in sorted(Path('side/raw').glob('*.json'))]
rows=[]
for x in results:
    def peak(k):return max((z[k][1] for z in x['checks'] if k in z),default=0.) if x.get('checks') else ''
    rows.append(dict(case=x['case'],arm=x['arm'],mode=x['fold'],trial=x['trial'],degree=x['degree'],frequency=x['frequency'],
                     rhs=x['rhs'],seed=x['seed'],n=4*x['n'],core=x['core'],condition=x['condition'],gate=x['gates'],
                     field=max(x['field']) if x.get('field') else '',misses=x.get('over',''),eq=peak('total'),solve=peak('solve'),
                     operator=peak('operator'),rank=max(x['ranks']+[0]),corrected=sum(v.get('retained_corrected_columns',0)for v in x['extra']),
                     retained=x['retained'],seconds=x['wall'],rss=x['rss'],digest=x['digest']))
table('resonance',rows)
Path('tables/resonance.json').write_text(json.dumps(results,allow_nan=False)+'\n')
