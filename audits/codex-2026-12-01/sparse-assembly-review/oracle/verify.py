"""Quick independent replay of the targeted block comparisons from complex coefficients."""
from pathlib import Path
import json
import numpy as np
root=Path(__file__).resolve().parent
for name in ('low','check'):
    meta=json.loads((root/'results'/(name+'.json')).read_text())
    with np.load(root/'results'/(name+'.npz')) as z:
        for pol in ('TE','TM'):
            ref=z[pol+'_inspected_dense']
            for method in ('full','contiguous','shuffled','individual'):
                assert np.max(np.abs(z[pol+'_inspected_'+method]-ref))<1e-16
            allrows=np.asarray(z['inspected_rows'])
            allcols=np.asarray(z['inspected_cols'])
            for key in meta['singletons']:
                i,j=map(int,key.split(','))
                a=ref[allrows==i][:,allcols==j].item()
                for kind in ('row','column','single'):
                    assert abs(z[f'{pol}_{i}_{j}_{kind}'].item()-a)<1e-16
for degree,worst_row in ((2,432),(3,653)):
    prefix=root/'results'/f'p{degree}_target'
    me=json.loads(prefix.with_suffix('.json').read_text())
    with np.load(prefix.with_suffix('.npz')) as z:
        idx=int(np.flatnonzero(z['tree_rows']==worst_row).item())
        assert z['physical_rows'][idx]==me['physical_row']
        for pol in ('TE','TM'):
            ref=z[pol+'_dense']; bound=np.max(np.sum(abs(ref),axis=1))
            ratios={}
            for variant in ('list','shuffled','one_column','isolated'):
                r=ref[idx:idx+1] if variant=='isolated' else ref
                vals=z[pol+'_'+variant]
                err=np.abs(vals-r)
                rr=np.max(np.sum(err,axis=1))/bound
                ratios[variant]=float(rr)
                assert rr<1e-11
                assert np.isclose(err.max(),me['counts'][pol+'_'+variant]['maxabs'],rtol=1e-12,atol=1e-30)
            for j in (0,ref.shape[1]//2,ref.shape[1]-1):
                assert abs(z[pol+f'_singleton_{j}'].item()-ref[idx,j])/bound<1e-11
            print(degree,pol,ref.shape,'worst row error normalized by LOCAL block norm',max(ratios.values()))
