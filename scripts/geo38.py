"""Smooth analytic parameterizations shared only as geometry with the independent reference."""
import numpy as np

def physics(family,core,loss):
    if family=='ring':return [1.,3.4-.08j,complex(core,-loss)],[1.,1.,1.]
    if family=='lobes':return [1.,3.07-.063j,complex(core,-1.2-loss)],[1.,1.,1.36-.08j]
    return [1.,3.07-.063j,complex(core,-loss)],[1.,1.,1.]

def xy(family,n):
    t=-2*np.pi*np.arange(n)/n
    if family=='ring':return [.10*np.column_stack((np.cos(t),np.sin(t))),.045*np.column_stack((np.cos(t),np.sin(t)))]
    j={'skew':13,'lobes':0}[family]
    angle,phase=np.random.default_rng(39000+j).uniform(-np.pi,np.pi,size=2)
    def rot(z,phi):
        c,s=np.cos(phi),np.sin(phi)
        return z@np.array([[c,s],[-s,c]])
    def curve(a,b,phi,power,warp,dx,dy):
        r=1+warp*(np.cos(power*t+phase)+.38*np.sin(3*t-.6))
        return rot(rot(np.column_stack([a*r*np.cos(t),b*r*np.sin(t)]),phi)+[dx,dy],angle)
    return [curve(.137,.098,0,4+j%6,[.123,.053][j%6],0,0),
            curve(.049,.016+.004*(j%5),.71+phase,3+j%4,.12,.019,-.012)]

def coordinates(family,n,variant):
    smooth=xy(family,n)
    def subdiv(i):
        old=xy(family,n//2)[i]
        out=np.empty_like(smooth[i])
        out[::2]=old
        out[1::2]=(old+np.roll(old,-1,0))/2
        return out
    def compensate(z):
        # Offset vertices outward by the normal component of the mean leading chord error.
        before,after=np.roll(z,1,0),np.roll(z,-1,0)
        tangent=after-before
        u=(2*z-before-after)/12
        return z+u-tangent*((u*tangent).sum(1)/(tangent*tangent).sum(1))[:,None]
    if variant=='fixed':return [subdiv(0),subdiv(1)]
    if variant=='inner':return [subdiv(0),smooth[1]]
    if variant=='outer':return [smooth[0],subdiv(1)]
    if variant=='mean':return list(map(compensate,smooth))
    if variant=='innermean':return [smooth[0],compensate(smooth[1])]
    assert variant=='sample'
    return smooth

def text(family,n,variant,core,loss):
    lines=['Title: held out']
    for i,(flag,z) in enumerate(zip(['3 1 0 1 0','5 1 0 1 2'],coordinates(family,n,variant))):
        lines+=['Segment: loop'+str(i),'properties: '+flag]
        lines+=[' '.join('%.16g'%v for v in (*a,*b)) for a,b in zip(z,np.roll(z,-1,axis=0))]
    eps,mu=physics(family,core,loss)
    lines+=['','IBCS_Resistances:','','Dielectrics:']
    for k in (1,2):
        lines.append(' '.join('%.16g'%v for v in (k,eps[k].real,eps[k].imag,mu[k].real,mu[k].imag)))
    return '\n'.join(lines+[''])
