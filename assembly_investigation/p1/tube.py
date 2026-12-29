from modal import *
import time,resource,sys,warnings

def shape(level,slots,step=.56,cut=None):
    # Parametrized meridian with circular fillets and geometric grading.
    pieces=[]
    def segment(length,func,left,right):
        # desired spacing increases away from corners
        ds=np.linspace(0,length,2001)
        pitch=np.minimum(np.minimum(left+.24*ds,right+.24*(length-ds)),step)/level
        u=np.r_[0,np.cumsum(np.diff(ds)/pitch[1:])]
        n=int(np.ceil(u[-1]))
        def at(d):
            q=np.interp((np.arange(n)+d)/n*u[-1],u,ds)
            return np.array(np.broadcast_arrays(*func(q))).T
        pieces.append((at(.5),at(.85),at(.95)-at(.05)))
    def line(r,z,endr,endz,l,rh):
        L=np.hypot(endr-r,endz-z)
        c,s=(endr-r)/L,(endz-z)/L
        segment(L,lambda x:(r+x*c,z+x*s,s,-c),l,rh)
    def arc(r,z,R,a,b,l,rh):
        sign=np.sign(b-a)
        def point(x):
            t=a+sign*x/R
            return r+R*cos(t),z+R*sin(t),sign*cos(t),sign*sin(t)
        segment(R*abs(b-a),point,l,rh)
    if cut:
        z=-20.-cut
        arc(0,z,3.,-pi/2,0,step,step)
        size=step
    else:
        base=.45
        line(0,-30,3-base,-30,step,.09)
        arc(3-base,-30+base,base,-pi/2,0,.09,.09)
        z=-30+base
        size=.09
    for y in sorted(slots):
        a,b=y-.125,y+.125
        d=.055; l=d/4
        line(3,z,3,a-d,size,l)
        arc(3-d,a-d,d,0,pi/2,l,l)
        line(3-d,a,2.5+d,a,l,l)
        arc(2.5+d,a+d,d,-pi/2,-pi,l,l)
        line(2.5,a+d,2.5,b-d,l,l)
        arc(2.5+d,b-d,d,pi,pi/2,l,l)
        line(2.5+d,b,3-d,b,l,l)
        arc(3-d,b+d,d,-pi/2,0,l,l)
        z=b+d; size=l
    if cut:
        line(3,z,3,-18+cut,size,step)
        arc(0,-18+cut,3.,0,pi/2,step,step)
    else:
        line(3,z,3,14,size,step)
        # Tangent ogive with spherical tip, tangent circles.
        h=16-.3; R=(h*h+9-.3**2)/(2*(3-.3))
        angle=np.arctan2(h,R-3)
        arc(3-R,14,R,0,angle,step,.06)
        arc(0,30-.3,.3,angle,pi/2,.06,.06)
    x,v,dx=map(np.vstack,zip(*pieces))
    spacing=np.linalg.norm(dx[:,:2],axis=1)/.9
    p=x.copy()
    p[:,:2]-=np.minimum(np.minimum(2.6*spacing,1.55),.62*x[:,0]/np.maximum(.001,x[:,2]))[:,None]*p[:,2:]
    return x,p,v

def run(f,Z,level,slots,az,step=.56):
    t=time.time()
    prof=shape(level,slots,step)
    F,e,sz=solve_body(prof,f,az,Z,12 if level<1.3 else 16,7 if level<1.3 else 10)
    print(f,Z,level,slots,sz,'rms',round(e,7),'s',round(time.time()-t,2),
          'MiB',round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024),flush=True)
    return F

if __name__=='__main__':
    f=float(sys.argv[1])
    Z=float(sys.argv[2])
    slots=list(map(float,sys.argv[3:]))
    az=np.arange(-90,91,2)
    last=None
    for level in [1.,1.45,1.95]:
        F=run(f,Z,level,slots,az)
        if last is not None:
            err=abs(20*np.log10(abs(F/last)))
            print(np.percentile(err,[50,90,100],axis=1),flush=True)
        last=F
