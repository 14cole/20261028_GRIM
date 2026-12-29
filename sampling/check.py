"""An analytically tractable two-cluster model of integrity.compare, not an EM solver."""
import math
from types import SimpleNamespace as NS
from unittest.mock import patch
import numpy as np
N=1152; H=N//2; L=8
# Affected rows contained in one leaf. All affected entries differ by 1e-6.
blocks=[(0,850,1,1),(1,865,4,4),(8,860,8,8),(0,850,8,64),(0,H,8,H)]
def miss(i,j,r,c):
    assert i%L+r<=L and i<H<=j and j+c<=N
    # 48 strata of 3 leaves; 16 strata of 72 patch starts.
    rm=1-r/(3*L)
    cm=math.prod(1-max(0,min(b+72,j+c)-max(b,j-2))/72 for b in range(0,N,72))
    few=math.comb(H-c,4)/math.comb(H,4)
    return rm*cm,cm*(rm*few+(1-r/L)*(1-few))
def simulate(ns,seed):
    rng=np.random.default_rng(seed)
    for i,j,r,c in blocks:
        nr=nc=0
        for _ in range(ns//1000):
            a=rng.integers(0,3,(1000,48))*L+rng.integers(0,L,(1000,48))+np.arange(48)*3*L
            b=rng.integers(0,72,(1000,16))+np.arange(16)*72
            passed=~(np.any((a>=i)&(a<i+r),1)|np.any((b>=j-2)&(b<j+c),1))
            nr+=passed.sum()
            can=~np.any(a//L==i//L,1)
            partial=rng.integers(0,L,1000)<r
            seen=rng.hypergeometric(c,H-c,4,1000)>0
            nc+=(passed&~(can&partial&seen)).sum()
        obs=np.array([nr,nc])/ns; exact=np.array(miss(i,j,r,c))
        print('support',i,j,r,c,'exact',exact,'observed',ns,obs)
        assert max(abs(obs-exact))<.006

class Example:
    n=N; width=2
    coordinates=np.zeros((N,2))
    tree=NS(order=np.arange(N),left=np.r_[np.full(144,-1),0,72],parent=np.r_[144+np.arange(144)//72,-1,-1],
            start=np.r_[np.arange(144)*L,0,H],stop=np.r_[np.arange(1,145)*L,H,N])
    near=[(i,[(i//72*H,(1+i//72)*H)],None) for i in range(144)]
    up=down=[(0,0,(i*L,(i+1)*L,True),np.ones((1,L)),i) for i in range(144)]
    m2l=[(144,0,None,None,[145]),(145,0,None,None,[144])]
    media_slices=[(slice(None),)*3]
    def scales(self):return NS(row=np.ones(N),column=np.ones(N),norm=1,scaled_norm=1)
    def damage(self,t):
        i,j,r,c=t;self.rows=slice(i,i+r);self.cols=slice(j,j+c)
    def __matmul__(self,x):
        y=x.copy()
        y[self.rows]+=1e-6*np.sum(x[self.cols],axis=0)
        return y
    def adjoint(self,x):
        y=x.copy()
        y[self.cols]+=1e-6*np.sum(x[self.rows],axis=0)
        return y

def compare():
    from ghost_backend.fmm import integrity as I
    def oracle(_,r,c):return [(r[:,None]==c).astype(complex)]
    f=Example()
    with patch.object(I,'exact_blocks',oracle),patch.object(I,'special',lambda *_:np.array([],int)):
        for block in [(0,H,0,0),*blocks]:
            f.damage(block)
            values=[]
            for seed in range(48):
                I.compare([f],None,seed=seed,enforce=False)
                values.append(int(I.acceptable(f.comparison)))
                assert f.comparison['leaf_rows']==96
            print('compare',block,sum(values),'/ 48 missed',''.join(map(str,values)))
            if not block[2]:assert all(values)
            if block==blocks[-1]:assert not any(values)
            if block==blocks[0]:assert 0<sum(values)<48
if __name__=='__main__':
    simulate(200000,81);simulate(1000000,8109)
    compare()
