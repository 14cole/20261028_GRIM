"""ODE in radius, independent of the annular basis in map.py."""
from map import *
from scipy.integrate import solve_ivp
def radial(f,r,d,e,m,pol,free):
    K=k(f);n=np.arange(int(np.ceil(K*r))+18)
    x=K*(r-d*(.5 if free else 1));y=x+K*d
    a,b=(e,m) if pol=='HH' else (m,e)
    j,jp=sp.jv(n,x),sp.jvp(n,x)
    u,v=(j,jp) if free else ((j*0,j*0+1) if pol=='HH' else (j*0+1,j*0))
    def fun(t,s):
        u,v=s.reshape(2,-1)
        return np.r_[v*b,-v/t+(n**2/(t*t*b)-a)*u]
    s=np.r_[u,v].astype(complex)
    s/=np.tile(np.maximum(abs(u),abs(v)),2)
    sol=solve_ivp(fun,(x,y),s,method='DOP853',atol=1.e-13,rtol=1.e-12)
    assert sol.success
    u,v=sol.y[:,-1].reshape(2,-1)
    C=(v*sp.jv(n,y)-u*sp.jvp(n,y))/(u*sp.h2vp(n,y)-v*sp.hankel2(n,y))
    return 4j*np.dot(np.where(n==0,1,2)*(-1.)**n,C)
if __name__=='__main__':
    for case in [(18,5,2,4-.1j,1,'VV',False),(17.8,51.562,.762,4-.1j,1,'VV',False),
                 (10,5,.25,2.5,1,'VV',True),(18,100,2,10-5j,1,'HH',False)]:
        z=radial(*case);w=modes('shell' if case[-1] else 'backed',*case[:-1])
        print(case,z,w,abs(z/w-1));assert abs(z/w-1)<1.e-8
    check()
