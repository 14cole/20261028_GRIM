"""Inject arithmetic faults in an FMM product in memory. No edits to library files."""
from unittest.mock import patch
import os,sys
from compare import *
from ghost_backend.fmm import integrity,assembly,media,passes,tree
from ghost_backend.execution.options import execution_scope
from ghost_backend.execution import cpu

def trial(name,degree,damage,seed,kind='point'):
    offset=1000. if name=='away' else 0.
    if name=='body':
        items=[pec(cases['random7'][0][-1]*11+[10000.,-10000.])]
        n=-25
    else:
        x=[-1.,1.] if name!='short' else [-1.,-.999999,1.]
        items=[(1,5 if name=='film' else 1,0,0,np.c_[x,np.zeros(len(x))]+offset)]
        n=-45
    tag=f'probe_{name}_{degree}_{kind}_{damage}_{seed}'
    cfg=dict(basis_order=degree,mesh_strategy='global',factorization='compressed',
             assembly_threads=1,blas_threads=1,rhs_compression='off')
    stats=[]
    original=passes.product
    def product(f,x,transposed=False,order=None):
        y=original(f,x,transposed,order)
        if hasattr(f,'fault'):
            i,j,value=f.fault
            if transposed: i,j=j,i
            y[i]+=value*x[j]
        return y
    def compare(ops,oracle,*args,**kw):
        for f in ops:
            i,j=f.order[f.n//5],f.order[4*f.n//5]
            diag=media.exact(f.oracle,np.array([i]),np.array([i]))[0][0,0]
            if kind=='block':
                a=integrity.arrays(f.near[0][-1])[0][0]
                a.flat[0]+=damage*diag
            else:
                if kind=='diagonal': j=i
                f.fault=i,j,damage*diag
            stats.append(dict(n=f.n,i=int(i),j=int(j),diag=diag,
                              loose=len(media.special(f.oracle,f.coordinates,True)),far=len(f.m2l)))
        try:
            return integrity.compare(ops,oracle,seed)
        finally:
            for f,t in zip(ops,stats[-len(ops):]): t.update(comparison=f.comparison)
    with patch.dict(os.environ,GHOST_2D_MIRROR_LU='0',GHOST_HMATRIX_MIN_UNKNOWNS='1'),patch.object(tree,'LEAF',24),execution_scope(cfg,limit_blas=True),cpu._STATE.override(cpu.CPUState(kernel_only=True)),patch.object(assembly,'compare',compare),patch.object(passes,'product',product):
        r=run(tag,geo(items,n),mono,[11.,30.,66.,82.,93.,154.,212.,316.])
    save('stats_'+tag,stats)
    print('operator',[(t['n'],t['loose'],t['far'],integrity.acceptable(t['comparison']) if t['comparison'] else '-') for t in stats])
    if r and damage:
        base=read(f'probe_{name}_{degree}_point_0_123')['result']
        for p in ('HH','VV'):
            z=field(base,p)
            diff=abs(field(r,p)-z)
            print(tag,p,'peak',diff.max()/abs(z).max(),'local',max(diff/abs(z)), 'at',diff.argmax())
if __name__=='__main__':
    for name,d in [('card',1),('card',2),('card',3),('short',1),('away',1),('body',1),('film',1)]:
        for scale in (0,1e-10,.5):
            trial(name,d,scale,123)
        trial(name,d,.5,123,'diagonal')
        trial(name,d,.001,123,'block')
