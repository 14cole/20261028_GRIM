"""Recheck an initial RHS hash mismatch without bypassing a single assertion."""
from campaign import *
import numpy as np
arms['refhalf']='stock'
for key in sys.argv[1:]:
    src=Path('audits')/key
    refs=[]
    for name,subset in [('ref',['parent','solo']),('refhalf',['half','combo'])]:
        d=Path('matched')/key/name
        d.mkdir(parents=True,exist_ok=True)
        for arm in subset:
            for suf in ['.json','.npy']+[f'-x{i}.npy' for i in range(4)]:
                output=d/(arm+suf)
                if not output.exists():
                    output.hardlink_to(src/(arm+suf))
        run(d,key,'ref',name)
        refs.append(json.loads((d/(name+'.json')).read_text()))
    x,y=refs
    assert x['mesh']==y['mesh'] and x['scene']==y['scene']
    a,b=[np.load(Path('matched')/key/k/(k+'.npy')) for k in ['ref','refhalf']]
    x['between_dense']=float(np.max(np.abs(a-b)/np.max(abs(a),axis=0)))
    x['comparisons'].update(y['comparisons'])
    for first,second in zip(x['batches'],y['batches']):
        first['audit'].update(second['audit'])
    with (src/'ref.json').open('x') as fp: json.dump(x,fp)
    print(key,x['between_dense'],flush=True)
    for base in [src,Path('matched')/key/'ref',Path('matched')/key/'refhalf']:
        for file in base.glob('*-x[0-3].npy'):
            file.unlink()
