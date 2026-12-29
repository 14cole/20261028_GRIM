"""The trial of thin_wave.py on a thin round plate in 3-D, with a rounded rim, seen near its plane: thin_disk.py TREE GHZ

Said are VV less GHOST's solution for round bodies: main, the edge rule of UPD-212, and the field of a half plane along both skins.
"""
from lib import *
src=open('grazing.py').read().replace('ghz=float(sys.argv[2])','ghz=0.'); exec(src[src.index('from scipy.special'):src.index("if __name__=='__main__':")])
def F(xi): return 0.5*(1+half(xi))
def disk(radius,thick,steps=8):
    """outline (r, z) of a disk with a rounded rim, from the top's middle to the bottom's, inches"""
    t=thick/2; v=np.linspace(np.pi/2,-np.pi/2,steps+1); rim=np.c_[radius-t+t*np.cos(v),t*np.sin(v)]
    return np.r_[[[0.,t]],rim,[[0.,-t]]]
def model(radius,thick,ghz,up,rear=True,front=True):
    """VV and HH parts are not both given: VV only. Skins sampled in rings; up = degrees above the plane; look in the x-z plane"""
    k=2*np.pi*ghz/WAVE; R0=radius*INCH; t=thick*INCH/2; flat=R0-t; step=WAVE/ghz/16
    nr=max(8,int(np.ceil(flat/step))); r=(np.arange(nr)+.5)*flat/nr; pts=[];area=[]
    for q in r:
        m=max(12,int(np.ceil(2*np.pi*q/step))); a=2*np.pi*(np.arange(m)+.5)/m; pts.append(np.c_[q*np.cos(a),q*np.sin(a)]); area.append(np.full(m,2*np.pi*q*flat/nr/m))
    pts=np.concatenate(pts); area=np.concatenate(area)
    n=max(200,int(np.ceil(2*np.pi*R0/step*2))); a=2*np.pi*(np.arange(n)+.5)/n; edge=np.c_[np.cos(a),np.sin(a)]*R0; ds=2*np.pi*R0/n
    out=[]
    for e in np.radians(up):
        look=np.array([np.cos(e),0,np.sin(e)]); ce,se=np.cos(e),np.sin(e)
        # detour from the front rim to each point of the skin: shortest way in, along the skin, less the direct way
        def detour(p,extra=0.):
            best=np.full(len(p),np.inf); fr=edge[edge[:,0]>-1e-9]
            for i in range(0,len(p),4000):
                d=p[i:i+4000,None]-fr[None]; best[i:i+4000]=(np.linalg.norm(d,axis=2)+d[:,:,0]*ce).min(1)
            return np.maximum(best,0.)
        det=detour(pts); xi=np.sqrt(k*det); field_=0j
        for side in (1,-1):
            lit=side*se>=0; u=2*F(xi if lit else -xi)
            field_+=-1j*k/(2*np.pi)*np.sum(u/2*(side*se)*np.exp(2j*k*(pts[:,0]*ce+side*t*se))*area)
        # the rim, a half cylinder of radius t: front part with the undisturbed field (u=1), and rear part
        if front:
            v=(np.arange(24)+.5)/24*np.pi-np.pi/2                                   # angle on the rounding, from the bottom to the top
            for vv in v:
                nx=np.cos(vv); nz=np.sin(vv); ring=np.c_[np.cos(a),np.sin(a)]*(R0-t+t*nx); nd=ring[:,0]/np.linalg.norm(ring,axis=1)*nx*ce+nz*se
                dt=np.maximum(detour(ring),0.); facing=np.sign(nz*se) if abs(se)>1e-9 else 0.
                x_=np.sqrt(k*dt)*facing; u=2*F(x_)
                field_+=-1j*k/(2*np.pi)*np.sum(u/2*nd*np.exp(2j*k*(ring[:,0]*ce+t*nz*se)))*(2*np.pi*(R0-t+t*nx)/n)*(t*np.pi/24)
        # rear rim: fringe of a half plane, with what differs between the two skins, twice (in and out)
        if rear:
            nrm=edge/R0; back=nrm[:,0]<0; tang=np.c_[-nrm[:,1],nrm[:,0]]; p=edge[back]
            g=half(np.sqrt(k*detour(p)))
            sinb=np.sqrt(np.maximum(1-(tang[back][:,0]*ce)**2,1e-12)); inward=-nrm[back][:,0]*ce/sinb; ang_=np.arctan2(se/sinb,inward)
            el,mg=ORIGINAL(np.full(back.sum(),2*np.pi),np.maximum(ang_,1e-6)); optics=-.5*np.tan(np.maximum(ang_,1e-6)); total=mg+optics
            # across the edge: the part of the wave whose H runs along the edge; H is horizontal for VV, across the look
            along=tang[back][:,1]/sinb                                              # H (y) along the edge, measured in the plane across the edge
            field_+=-np.sum((total*g*g-optics*g)*along**2*np.exp(2j*k*(p[:,0]*ce)))*ds/(2*np.pi)*1.
        out.append(field_)
    return db(np.array(out))
if __name__=='__main__':
    ghz=float(sys.argv[2]); up=np.r_[np.arange(0,10,1.),np.arange(10,61,2.5)]; low=up<10
    print(f'{ghz:g} GHz, VV less GHOST, average and share within 3 dB, 0-10 | 10-60 deg above the plane of the disk')
    for radius,thick in ((6,.25),(10,.25),(10,.5),(16,.25)):
        if radius*ghz>40: continue
        line=disk(radius,thick); ex=exact3(line,ghz,90-up); tri=turned(line,72); L=looks3(90-up,az=0.02)
        old,new=(db(field(tri,L,ghz,rule)[:,0,:2]) for rule in (False,True)); m=model(radius,thick,ghz,up)
        say=lambda d:f'{d[low].mean():+5.1f} ({np.mean(np.abs(d[low])<=3):4.0%}) {d[~low].mean():+5.1f} ({np.mean(np.abs(d[~low])<=3):4.0%})'
        print(f'radius {radius:3g} in, {thick:g} in thick: VV main {say(old[:,0]-ex[:,0])}  rule {say(new[:,0]-ex[:,0])}  half plane {say(m-ex[:,0])}   HH main {say(old[:,1]-ex[:,1])} rule {say(new[:,1]-ex[:,1])}',flush=True)
        print('     exact VV  '+' '.join(f'{ex[np.argmin(np.abs(up-a)),0]:6.1f}' for a in (0,2,5,10,15,20,30,45,60))+'\n     rule      '+' '.join(f'{(new-ex)[np.argmin(np.abs(up-a)),0]:+6.1f}' for a in (0,2,5,10,15,20,30,45,60))+'\n     half plane'+' '.join(f'{(m-ex[:,0])[np.argmin(np.abs(up-a))]:+6.1f}' for a in (0,2,5,10,15,20,30,45,60)),flush=True)
