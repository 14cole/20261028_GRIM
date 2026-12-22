"""Extract the pinned G2D-0054 identifiers, no machine-specific paths."""
from pathlib import Path
import json,csv,hashlib
d=Path(__file__).resolve().parent
prior=d.parent/'study'/'results'
data={}
sources=json.loads((prior/'manifest-scale.json').read_bytes())
for row in csv.DictReader((prior/'scale.csv').open()):
    k=row['key']
    if k in ('fan','cards') and row['arm']=='together':
        details=next(r for r in sources if r['key']==k and r['arm']=='together')
        data[k]=dict(mesh=row['mesh'],fields=row['fields'],scene=row['scene'],
                     solution=details['solution'],rhs=details['rhs'])
(d/'results'/'matched.json').write_text(json.dumps(data,indent=2)+'\n')
