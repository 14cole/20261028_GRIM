"""Freeze options for both drawings before either constrained run."""
import numpy as np
SPACES=('T8','T8c','T12','L12','G12')
GHZ={'center':10.,'low':9.9999,'high':10.0001}
# Fit only the first half of the paired body samples in the half test.
# Add three inboard fin sites per fin only in the near test.
TESTS={'plain':(0.,()),'W1':(1.,tuple(range(48))),
       'weak':(.1,tuple(range(48))),'strong':(10.,tuple(range(48))),
       'half':(1.,tuple(range(24))),'near':(1.,tuple(range(48))+tuple(range(79,82)))}
ZONES={'first':(0,24),'second':(24,48),'body':(48,79),'inboard':(79,82),'tipward':(82,85)}
def rows(name):return (3*np.asarray(TESTS[name][1],int)[:,None]+np.arange(3)).ravel()
def length(t,ed,H,q):
    # The normalized RWG integrated on one triangle equals
    # sign * (centroid - opposite corner) / 2. Sum local test magnitudes.
    from scipy.sparse import coo_matrix
    M=H@q
    nt=len(t)
    vectors=(t.mean(1)[:,None,:]-t)*np.sign(ed)[:,:,None]/2
    pos=(3*np.arange(nt)[:,None,None]+np.arange(3))
    B=coo_matrix((vectors.ravel(),(np.broadcast_to(pos,t.shape).ravel(),
        np.repeat(abs(ed).ravel()-1,3))),shape=(3*nt,M.shape[0])).tocsr()
    A=(B@M).tocsr()
    a=A.conj().multiply(A).real
    m=(a[0::3]+a[1::3]+a[2::3]).tocsr()
    m.data=np.sqrt(m.data)
    # One physical representative per orbit, undo the half amplitude
    # of the unitary four-sector transform on each physical copy.
    d=np.asarray(m.sum(axis=0)).ravel()/2.
    assert d.min()>1.e-7 and d.max()<1.
    return d
