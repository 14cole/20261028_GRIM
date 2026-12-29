"""Alternative assembly checks on the selected extreme cases. No GHOST imports."""
import reference as ref
import numpy as np
import scipy.special as sp
import ring

def direct_cylinder(t,er,mr,h,N):
    # Two independent J/Y shell fields, two exterior Hankel fields.
    # Four Maxwell traces at R and tangential E at R-h. No admittance elimination.
    k=ref.K
    kz=-k*np.sin(np.deg2rad(t))
    S=np.zeros((2,2),complex)
    for n in range(-N,N+1):
        def traces(b,r,e,m):
            q2=k*k*e*m-kz*kz
            q=np.sqrt(q2+0j)
            u=b(n,q*r)
            du=q*(b(n-1,q*r)-b(n+1,q*r))/2
            return np.array([[u,0.],[0.,u],
                 [-kz*n*u/(r*q2),-1j*k*m*du/q2],[1j*k*e*du/q2,-kz*n*u/(r*q2)]])
        R=ref.RADIUS
        A=np.block([[traces(sp.hankel1,R,1,1),-traces(sp.jv,R,er,mr),-traces(sp.yv,R,er,mr)],
                    [np.zeros((2,2)),traces(sp.jv,R-h,er,mr)[[0,2]],traces(sp.yv,R-h,er,mr)[[0,2]]]])
        B=np.vstack([-traces(sp.jv,R,1,1),np.zeros((2,2))])
        scale=1./np.max(abs(A),axis=0)
        x=scale[:,None]*np.linalg.solve(A*scale,B)
        S+=2*(-1.)**n*x[:2]
    return S @ np.diag([1,-1])

def fourier(q,N,Q,T=16):
    """Air maps in Fourier space, no physical-space Hankel quadrature."""
    x,w=ring.contour(q,N,T=T,Q=14)
    s,c=ref.project(x,N)
    u,v=ref.project(-x,N)
    y=1j*np.sqrt(q*q-x*x+0j)
    R=(c*(w/y))@v.T
    D=(s*(w*y))@u.T
    return (R+R.T)/2,(D+D.T)/2

def compare():
    for m,h in [('resin',2.),('absorber',1.)]:
        args=ref.LAYERS[m]
        S=ref.cylinder(ref.K,75.,*args,h=h,N=20)
        for n in (6,10,14):
            print('direct cylinder',m,n,'max abs',np.max(abs(direct_cylinder(75.,*args,h,n)-S)))
    for t,w,m in [(75.,6.,'absorber'),(60.,12.,'absorber'),(75.,12.,'resin')]:
        baseline=ref.groove(ref.K,t,*ref.LAYERS[m],w,N=40)
        physical=ref.operators
        try:
            for T in (8,16,32):
                ref.operators=lambda *args: fourier(*args,T=T)
                other=ref.groove(ref.K,t,*ref.LAYERS[m],w,N=40)
                print('groove',t,w,m,T,'max abs',np.max(abs(other-baseline)))
        finally:
            ref.operators=physical
    for n in [40,80]:
        r=ring.ring(12.,6.,*ref.LAYERS['absorber'],N=n)
        print('ring',n,r.diagonal())

if __name__=='__main__':
    compare()

if __name__=='__main__':
    # A one-percent coefficient fault, in memory only. Detection uses the direct representation.
    import inspect
    damaged=inspect.getsource(ref.cylinder).replace('(A-1)*p*1j','1.01*(A-1)*p*1j')
    code=vars(ref).copy()
    exec(damaged,code)
    er,mr=ref.LAYERS['resin']
    target=direct_cylinder(75.,er,mr,2.,14)
    trial=code['cylinder'](ref.K,75.,er,mr,h=2.)
    print('1 percent coupling fault, max abs',np.max(abs(trial-target)))
    assert np.max(abs(trial-target))>1.e-3
    assert np.max(abs(ref.cylinder(ref.K,75.,er,mr,h=2.)-target))<1.e-10
