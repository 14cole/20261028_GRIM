"""Counterfactuals and alternative sketching seeds, in fresh processes."""
import sys, json, os, tempfile, pathlib, subprocess
from pathlib import Path
import jobs

def intervene():
    # Rerun dense LU on the explicitly reconstructed compressed matrix.
    # This removes the inverse and sweep as confounders. Never used to set fit weights.
    import numpy as np
    import trace37
    from scipy.linalg import lu_factor,lu_solve
    original=trace37.split
    def test(path,j,h,x,b):
        info=original(path,j,h,x,b)
        a=np.load(path/f'a{j}.npy')
        p=np.load(path/f'p{j}.npy')
        ref=np.load(path/'fields.npy')[:,j]
        alpha=complex(*info['alpha'])
        mat=np.empty_like(a)
        for r in h.near+h.dense_far+h.far:
            mat[np.ix_(h.order[r.start:r.stop],h.order[r.columns])]=r.values()
        def field(m):
            if os.environ.get('G2D37_BALANCE')=='1':
                from ghost_backend.linalg.workspace import equilibrated_scaling_and_norm_1
                rows,cols,_=equilibrated_scaling_and_norm_1(m)
                z=lu_solve(lu_factor(m/rows[:,None]/cols[None,:]),b/rows[:,None])/cols[:,None]
                info['balanced']=True
            else:
                z=lu_solve(lu_factor(m),b)
            return alpha*(p*z).sum(axis=0)
        def stats(u):
            e=abs(u-ref)/max(abs(ref))
            return [float(e.max()),int(sum(e>1.e-10))]
        base=field(mat)
        results={'dense_H':stats(base),'dense_A':stats(field(a))}
        for row in info['top'][:2]:
            corrected=mat.copy()
            r=next(v for v in h.far if v.row==row[0])
            sel=np.ix_(h.order[r.start:r.stop],h.order[r.columns])
            corrected[sel]=a[sel]
            fixed=field(corrected)
            results['replace_'+str(row[0])]=stats(fixed)+[float(max(abs(fixed-base))/max(abs(ref)))]
        layout=h.oracle.layout
        assert len(layout['ifaces'])==2
        info['region_sides']=[[int(s[k]) for k in ('r_m','r_p')] for s in layout['ifaces']]
        info['incident']=[int(i) for i,v in layout['region_props'].items() if v['has_incident']]
        assert not set(info['region_sides'][1]).intersection(info['incident'])
        start,n=layout['dof_map'][1,'minus']
        corrected=mat.copy()
        corrected[:,start:start+n]=a[:,start:start+n]
        results['replace_source']=stats(field(corrected))
        info['replay']=results
        return info
    trace37.split=test

def execute(key,arm,fold,tmp,trial):
    from study import run,cases,driver
    from ghost_backend.compressed import hmatrix as hm
    if fold=='trace':intervene()
    if '@' in key:
        name,seed=key.split('@')
        cases[key]=cases[name]
        init=hm.HMatrixOperator.__init__
        def seeded(self,*args,**kw):
            kw['seed']=int(seed)
            init(self,*args,**kw)
        hm.HMatrixOperator.__init__=seeded
    run(key,arm,fold,tmp,trial)

if __name__=='__main__':
    if sys.argv[1].endswith('.gz'):
        jobs.study=Path(__file__).resolve()
        jobs.main(*sys.argv[1:5],sys.argv[5:])
    else:execute(*sys.argv[1:])
