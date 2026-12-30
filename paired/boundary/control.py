from batch import *
from reference import groove
def plane(name,f,n=80):
    q=levels[n][0]
    W,H,mid,w,d,e,r,_=cases[name]
    eps=e+1j*r
    k=2*np.pi*f/299.792458
    t=roots_legendre(q)[0]
    p=np.exp(.5j*k*w*t[:,None]*look[0])
    core=np.zeros((q,q))
    hh=np.hstack([2j*k*w*look[1]*p,core])
    vv=np.hstack([2*p,core])
    ours=match(cases[name],f,n,q,(hh,vv))
    coeff=groove(k,0.,eps.conjugate(),1.,w,h=d,phi=theta,N=n,Q=3*n+80)
    other=-2j*np.array([coeff[:,0,0],-coeff[:,1,1]]).conj()
    print('plane peaks',np.max(abs(other),axis=1),'relative agreement',np.max(abs(ours-other),axis=1)/np.max(abs(other),axis=1),flush=True)
def checkopen(name,f,q,l):
    path=here/f'air_{name}_{f:g}_{q}.npy'
    if '--stored' in sys.argv:
        hh,vv=np.load(path)
    else:
        hh,vv=direct(name,f,q,l)
        np.save(path,np.array([hh,vv]))
    # direct returns two rows of both channels in the order plain then open
    method=load(name,f,160)
    print('air',name,f,q,score(method[1],vv-hh),'plain',score(method[2],hh),flush=True)
def shallow():
    geo=list(cases['C'])
    kw=2*np.pi*3*geo[3]/299.792458
    for n,r in [(80,.001),(160,.0001),(320,.00001)]:
        geo[4]=geo[3]*r
        q=levels[n][0]
        hh=np.zeros((q,len(theta)+q),complex)
        vv=np.zeros_like(hh)
        hh[:,18]=2j*kw
        vv[:,18]=2
        x=match(geo,3,n,q,(hh,vv),1.)[:,18]
        truth=np.array([1,-1])*4*kw**2*r
        print('shallow rel',n,r,abs(x/truth-1),flush=True)
    assert np.max(abs(x/truth-1))<.005
def controls():
    shallow()
    a=load('D',3,160)
    base=np.load(here.parents[1]/'plane/seam0.0005.npy')[-1]
    print('D prior air HH direct',score(a[1,:1,:19],base[:1]-base[1:]),flush=True)
    print('D symmetry',score(a[0],a[0,:,::-1]),flush=True)
    fault=score(1.01*a[0],a[0])
    print('fault',fault,flush=True)
    assert min(fault[:,0])>.5
    plane('B',1.93)
    plane('C',3.)
    # Change length and frequency units simultaneously, preserving all electrical lengths.
    geo=list(cases['B'])
    geo[:5]=np.array(geo[:5])/25.4
    inch=calc('B',1.93*25.4,160,geo)
    print('B equivalent units',score(inch[0],load('B',1.93,160)[0]),flush=True)
    for name,f in [('B',1.),('D',3.)]:
        for q,l in [(8,7),(11,9)]:
            checkopen(name,f,q,l)
if __name__=='__main__':controls()
