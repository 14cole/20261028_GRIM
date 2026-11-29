"""Compare all intermediate mesh controls against each numerical reference."""
from pathlib import Path
import json
import numpy as np
from candidates import refs,difference
p=Path(__file__).resolve().parent
rows={}
for folder in ('quant','spacing','runs'):
    for file in sorted((p/folder).glob('*.json')):
        rec=json.loads(file.read_text())
        field=np.load(file.with_suffix('.npy'))
        key=f"{rec['case']}/{rec['method']}{rec['n']}d{rec['depth']}"
        data=rows.setdefault(key,dict(errors={k:difference(field,v) for k,v in refs(rec['case']).items()},
             size=rec['dim'],stages=[],times=[],memory=[]))
        assert all(abs(data['errors'][k]-difference(field,v))<3.e-14 for k,v in refs(rec['case']).items())
        data['stages'].append(rec['numeric_s']);data['times'].append(rec['file_to_field_s']);data['memory'].append(rec['peak_mib'])
for k,r in rows.items():
    r['median']={key:float(np.median(r[key])) for key in ('stages','times','memory')}
(p/'spacing_results.json').write_text(json.dumps(rows,indent=2)+'\n')
for case,g,n in [('polygon','ghost3d0','ny6d0'),('polygon','ghost10d0','ny13d0'),('slot','ghost36d0','ny6d5'),('slot','ghost120d0','ny6d7')]:
    g,n=(rows[case+'/'+tag] for tag in (g,n))
    assert len(g['stages'])==3 and len(n['stages'])==3
    print(case,g['size'],n['size'],max(g['errors'].values()),max(n['errors'].values()),
          g['median'],n['median'],g['median']['stages']/n['median']['stages'])
