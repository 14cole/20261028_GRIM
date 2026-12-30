"""Independent X-band holdout, same gates and outputs as the original sweep."""
import numpy as np,sys,json
from pathlib import Path
root=Path(__file__).resolve().parent
geom=json.loads((root/'holdout.json').read_text())['F']
storage=root/'extra'
storage.mkdir(exist_ok=True)

def main(which):
    if which=='ghost':
        import pair,lips
        pair.cases['F']=geom
    elif which=='boundary':
        from boundary import ref
    else:
        from fem import sem
    for f in geom[-1]:
        if which=='ghost':
            if not (root/'raw'/f'F_{f:g}_study8_meters_5.json').exists():pair.execute('F',f)
            for cap in [8,4,2,1]:
                path=root/'lip32'/f'F_{f:g}_match{cap}_meters_5.json'
                m=json.loads(path.read_text()) if path.exists() else lips.lips('F',f,cap=cap)
                if m.get('match',{}).get('signal_check') or m.get('fill',{}).get('factor')==1:break
        elif which=='boundary':
            for order in [160,320]:
                path=storage/f'F_{f:g}_{order}.npy'
                if not path.exists():np.save(path,ref.calc('F',f,order,geom,.48))
                print(path.name,flush=True)
        else:
            for p in [5,6]:
                path=storage/f'F_{f:g}_{p}4.npz'
                if not path.exists():np.savez(path,**sem.compute(geom,f,p,4))
                print(path.name,flush=True)
if __name__=='__main__':
    mode=sys.argv[1]
    assert mode in ('ghost','boundary','fem')
    main(mode)
