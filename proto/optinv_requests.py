"""Convert the two independent comparisons for the interval ranker."""
from pathlib import Path
import json
rows=[]
for j in [json.load(open('cases/optinv.json'))[-1],json.load(open('cases/optinv_mirror.json'))]:
 layers=[dict(eps=material[0],mu=material[2],loss_tangent=0.,inches=g[0] if g[0]==g[1] else g) for material,g in zip(j['layers'][1:],j['grid'][1:])]
 rows.append(dict(name='optinv-'+j['name'],objective='peak',target_db=j['target'],keep=1,ohm_sq=j['grid'][0],layers=layers,GHz=j['f'],degrees=j['angles'],polarizations=[j['pol']],shared_percent=[v*100 for v in j['tol']]))
Path('cases/optinv_requests.json').write_text(json.dumps(rows,indent=1))
