"""Report archived fields against progressively finer GHOST and Nyström references."""
from pathlib import Path
import json
import re
import numpy as np
p=Path(__file__).resolve().parent
src=p.parent/'alternative'
def archive(case):
    fs=np.load(src/('sharp_fields.npz' if case=='slot' else 'panelized_fields.npz'))
    nys={k:fs[k] for k in fs.files if re.fullmatch(r'p\d+d\d+q24',k)}
    gh=np.load(src/('sharp_fields.npz' if case=='slot' else 'fields.npz'))
    pat=r'ghost_(\d+)' if case=='slot' else r'polygon_ghost_sub(\d+)'
    gos={f'g{m[1]}':gh[k] for k in gh.files if (m:=re.fullmatch(pat,k))}
    return {**nys,**gos}
def refs(case):
    if case=='slot':
        x=np.load(p.parent/'nystrom-crosscheck/results/fields.npz')
        return {'g256':x['native256'],'depth9':x['nystrom_depth9'],
                'depth11':np.load(p/'refs/slot-ny-6-11.npy'),'high_order':np.load(p/'refs/slot-ny-10-9.npy')}
    return {'g32':archive('polygon')['g32'],'g64':np.load(p/'refs/polygon-ghost-64-0.npy'),
            'p8depth5':np.load(p/'refs/polygon-ny-8-5.npy')}
def difference(a,b):
    return float(np.max(abs(a-b))/np.max(abs(b)))
if __name__=='__main__':
    data={}
    for case in ('polygon','slot'):
        r=refs(case);cases=archive(case)
        data[case]=dict(references={a:{b:difference(x,y) for b,y in r.items()} for a,x in r.items()},
                        candidates={k:{b:difference(x,y) for b,y in r.items()} for k,x in cases.items()})
        print(case)
        print(data[case]['references'])
        for k, v in data[case]['candidates'].items():print(k,*('%.3g'%f for f in v.values()))
    (p/'selection.json').write_text(json.dumps(data,indent=2)+'\n')
