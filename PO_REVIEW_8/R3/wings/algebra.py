"""Independent small dense check of the three modified coupling solves."""
import numpy as np
from wing_blocks import controls_at_cut

def test():
    rng=np.random.default_rng(810)
    perm=rng.permutation(30)
    u,v,h=np.split(perm,[10,17])
    k=np.r_[u,v]
    def draws(shape):return rng.normal(size=shape)+1j*rng.normal(size=shape)
    def field(W,I):return -(W*I).sum(axis=0)/(4*np.pi)
    def symmetric():
        p=draws((30,30))
        return p+p.T
    local=symmetric()
    A=local+symmetric()+45*np.eye(30)
    W=draws((30,7))
    fixed=draws(7)
    def solve(idx):
        return field(W[idx],np.linalg.solve(A[np.ix_(idx,idx)],W[idx]))
    whole=fixed+solve(perm)
    blocks=(u,v,local[np.ix_(u,v)],local[np.ix_(v,u)],0)
    q=controls_at_cut(blocks,A,W,fixed,field,whole)
    direct=A.copy()
    for j,l in [(u,v),(v,u)]:direct[np.ix_(j,l)]-=local[np.ix_(j,l)]
    # The sum of the two single-wing solves contains the idle wall twice.
    expected=dict(connected=whole,no_direct=fixed+field(W,np.linalg.solve(direct,W)),
                  no_mutual=fixed+solve(np.r_[u,h])+solve(np.r_[v,h])-solve(h),
                  uncoupled=fixed+solve(k)+solve(h))
    for name,w in expected.items():
        np.testing.assert_allclose(q[name],w,rtol=1.e-12,atol=1.e-12)
    print('Independent dense matrix controls passed.')
if __name__=='__main__':test()
