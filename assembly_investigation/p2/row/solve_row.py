"""Run in the separate Part 1 cluster solver environment."""
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'p1'))
import cluster as c

PITCH=[1.125,1.25,1.5,2,3,4,6,8,12,16]
F=3.0
R=0.5*.0254
K=2*np.pi*F*1e9/299792458
# Four helper centers at 0,1,3,4 cover translations by 1,2,3,4 pitches.
# Construct the fifth center by translation invariance. All five centers
# are then shifted together to (-2,-1,0,1,2) pitches along x.
def trial(pitch,lo,hi):
    d=.0254*pitch
    c.CENTERS=np.outer([0,1,3,4],[d,0,0])
    sw,inc,out,U,opt=c.setup(F,hi)
    M=len(sw)//4
    A=U.reshape(4,M,4,M)
    translations={i-j:A[p,:,q,:] for p,i in enumerate([0,1,3,4])
                  for q,j in enumerate([0,1,3,4])}
    phase=np.repeat(np.exp(-1j*K*d*c.D[:,0]),2)
    np.testing.assert_allclose(inc[M:2*M],inc[:M]*phase,atol=1e-12)
    np.testing.assert_allclose(out[:,M:2*M],out[:,:M]*phase[:,None],atol=1e-12)
    result={}
    for level,L in enumerate([lo,hi]):
        n=2*L*(L+2)
        a=np.sqrt(c.tdiag(K*R,sw.l[:n],sw.pol[:n],0))
        def field(positions):
            T=np.block([[translations[i-j][:n,:n] for j in positions] for i in positions])
            w=np.tile(a,len(positions))
            b=np.concatenate([inc[:n]*phase**i for i in positions])
            J=w[:,None]*np.linalg.solve(np.eye(len(w))-T*w*w[:,None],w[:,None]*b)
            B=np.concatenate([out[:,:n]*phase[:,None]**i for i in positions],axis=1)
            return np.einsum('ij,ji->i',B,J).reshape(-1,2).T.conj()
        parts={s:field(p) for s,p in [('single',[0]),('pair',[0,1]),
                ('skip',[0,2]),('triple',[0,1,2]),('full',[-2,-1,0,1,2])]}
        for s,v in parts.items():
            result[('' if level else 'lo_')+s]=v
    n=np.arange(1,40)
    b,a=[c.tdiag(K*R,n,i,0) for i in range(2)]
    exact=(-1j*np.sqrt(np.pi)/K*np.sum((-1)**n*(2*n+1)*(b-a))).conjugate()
    assert np.max(abs(result['single']/exact-1))<1e-6
    assert np.max(abs(result['full'][:,:180]-result['full'][:,180:]))<1e-8
    assert np.max(abs(result['full'][0,0]-result['full'][1,0]))<1e-12
    print('pitch',pitch,'orders',lo,hi,'max movement',
          np.max(abs(20*np.log10(abs(result['full']/result['lo_full'])))),flush=True)
    np.savez(f'cache/row_{pitch}.npz',lo=lo,hi=hi,pitch=pitch,**result)

if __name__=='__main__':
    Path('cache').mkdir(exist_ok=True)
    for p in PITCH:
        trial(p,6,9 if p<=1.25 else 8)
