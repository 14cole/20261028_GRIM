"""Independent signed incidence assembly of R2's touching-pair correction."""
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'R1'))
from solve import solve
from spaces import *

def convert(z,U):
    N=int(z['N'])
    ed=z['ed']
    t=np.arange(3*len(ed)).reshape(ed.shape)
    incidence=coo_matrix((flat(np.sign(ed)),(flat(t),idx(flat(ed)))),shape=(t.size,N)).tocsr()
    # Scatter local 3-by-3 blocks first in triangle-local coordinates,
    # then apply a single signed incidence matrix on both sides.
    def scatter(x,y,d):
        a,b=np.broadcast_arrays(t[x,:,None],t[y,None,:])
        return coo_matrix((flat(d),(flat(a),flat(b))),shape=(t.size,t.size)).tocsr()
    q=P.parent/'R2'
    w=np.load(q/'self_blocks.npz')['terms']
    diag=scatter(np.arange(len(ed)),np.arange(len(ed)),w[3]-w[1])
    with np.load(q/'edge_blocks.npz') as z:
        u,v=z['pairs'].T
        h=z['terms']
    edge=scatter(u,v,h[2]-h[0])
    A=incidence.T@(diag+edge+edge.T)@incidence
    assert error(A-A.T)<1.e-9*error(A)
    out=[]
    for W in U:
        H=A@W
        B=(W.conj().T@H).tocsr()
        assert error(W@B-H)<1.e-7*error(H)
        B.sum_duplicates()
        out.append(B.tocoo())
    return out
if __name__=='__main__':
    solve(Path(sys.argv[1]),P/'direct.npz','direct',list(GRIDS),convert)
