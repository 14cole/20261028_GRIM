"""Change only the 168 wall/fin Galerkin interactions and their transposes."""
from pathlib import Path
import sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parents[1]/'PO_REVIEW_16/R1'))
from solve import solve
from spaces import *

def substitute(source,choice,z,U):
    N=int(z['N'])
    with np.load(source/'cyclic.npz') as c,np.load(source/'edge_blocks.npz') as e:
        pair=c['pairs']
        ix=c['index']
        np.testing.assert_array_equal(pair,e['pairs'][ix])
        old=c['blocks'][1,:,0,0]
        np.testing.assert_array_equal(old,e['terms'][0,ix])
        new=c['blocks'][1,:,0,1] if choice=='cycle' else e['terms'][2,ix]
    x,y=pair.T
    assert len(pair)==168 and not z['mask'][x].any() and z['mask'][y].all()
    a=z['ed'][x];b=z['ed'][y]
    match=a[:,:,None]==-b[:,None,:]
    assert (match.sum((1,2))==1).all()
    np.testing.assert_array_equal(np.sort(b[match.any(1)]),np.sort(z['root']))
    delta=new-old
    ii,jj=np.broadcast_arrays(a[:,:,None],b[:,None,:])
    term=flat(delta*np.sign(ii)*np.sign(jj))
    A=coo_matrix((term,(idx(flat(ii)),idx(flat(jj)))),shape=(N,N)).tocsr()
    A=A+A.T
    # The sector projections must reproduce arbitrary complex physical
    # contractions of the original local blocks, including both directions.
    rng=np.random.default_rng(1707)
    v,w=rng.normal(size=(2,N))+1j*rng.normal(size=(2,N))
    def local(v,w):
        return np.einsum('ai,aij,aj->',v[idx(a)]*np.sign(a),delta,w[idx(b)]*np.sign(b))
    expected=local(v,w)+local(w,v)
    assert abs(v@(A@w)-expected)<1.e-11*abs(expected)
    projected=0.;out=[];err=[]
    for H in U:
        F=A@H
        B=(H.conj().T@F).tocsr()
        projected+=(H.T@v)@(B@(H.conj().T@w))
        err.append(error(H@B-F)/error(F))
        B.sum_duplicates()
        out.append(B.tocoo())
    rel=abs(projected-expected)/abs(expected)
    assert max(err)<2.e-6 and rel<2.e-6,(err,rel)
    print(choice,'sector contraction',rel,'sector map',max(err),flush=True)
    return out

def main(work,c,choice):
    assert c in ['A','B'] and choice in ['cycle','local']
    source=P.parent/'R2'/c
    with np.load(work/'mesh.npz') as m,np.load(source/'mesh.npz') as u:
        for key in ['t','k','far','near','hi']:np.testing.assert_array_equal(u[key],m[key])
    dest=P/choice
    dest.mkdir(exist_ok=True)
    solve(work,dest/(c+'.npz'),c,['12'],lambda z,U:substitute(source,choice,z,U))
if __name__=='__main__':main(Path(sys.argv[1]),*sys.argv[2:])
