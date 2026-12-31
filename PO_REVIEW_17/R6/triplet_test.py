"""A complex symmetric test with the smallest triplet known in closed form."""
from current17 import np,qr,lu_factor,lu_solve,weakest

def verify():
    rng=np.random.default_rng(41)
    def z(n,m):return rng.normal(size=(n,m))+1j*rng.normal(size=(n,m))
    n=84
    v=qr(z(n,n))[0]
    s=np.linspace(.5,2,n)
    s[:2]=[1.e-5,.1]
    A=(v*s)@v.T
    Q=qr(z(n+11,n),mode='economic')[0]
    R=z(14,n+11)
    D=z(n+11,19)
    b=Q.conj().T@D
    fac=lu_factor(A)
    u=lu_solve(fac,b)
    d=weakest(A,fac,Q@u,b,u,Q,R,D)
    w=np.outer(v[:,0].conj(),v[:,0].conj()@b)/s[0]
    e=-np.sum((Q@w)*D,axis=0)/(4*np.pi)
    def rel(x,y):return np.linalg.norm(x-y)/np.linalg.norm(y)
    sigma=abs(d['singular']/s[0]-1)
    field=rel(d['field'],e)
    root=rel(np.outer(d['vector'],d['coeff']),R@Q@w)
    assert max(sigma,field,root)<1.e-8
    print('Known symmetric example, relative errors for singular value, field and root',sigma,field,root)
if __name__=='__main__':verify()
