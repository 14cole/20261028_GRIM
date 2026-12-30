from sem import *
def small():
    x=Axis(np.array([0,1,2.,5]),4)
    for loss in [None,lambda u:1-1j*(u/3)**2]:
        y=Axis(np.array([0,.2,1.,3]),4,loss)
        k2=.44-.01j
        S=dtn(x,y,k2)
        B=np.kron(y.K,np.diag(x.m))+np.kron(np.diag(y.m),x.K)-k2*np.diag(np.kron(y.m,x.m))
        z=np.arange(len(B)).reshape(y.n,x.n)
        a=np.r_[z[0],z[-1],z[1:-1,0],z[1:-1,-1]]
        b=z[1:-1,1:-1].ravel()
        C=B[np.ix_(a,a)]-B[np.ix_(a,b)]@solve(B[np.ix_(b,b)],B[np.ix_(b,a)])
        err=np.max(abs(C-S))/np.max(abs(C))
        print('small',loss is not None,err)
        assert err<1e-8
def modes():
    for p,l in [(3,2),(4,3),(5,4)]:
        d=cases['A'];f=3
        k,x,y,z,mx,my,ids=axes(d,f,p,l)
        eps=d[5]+1j*d[6];k2=k*k*eps
        H,V=cavity(mx,my,k2,eps,1.)
        u=np.cos(np.pi*mx.x/d[3])[1:-1]
        r=np.sqrt(k2-(np.pi/d[3])**2)
        h=r/np.tan(r*d[4])
        hdisc=u@H@u/(u@(mx.m[1:-1]*u))
        t=np.sqrt(k2)
        v=-t*np.tan(t*d[4])/eps
        vdisc=V.sum()/d[3]
        print('modes',p,l,hdisc,vdisc,abs(hdisc/h-1),abs(vdisc/v-1))
    assert max(abs(hdisc/h-1),abs(vdisc/v-1))<.001
if __name__=='__main__':small();modes()
