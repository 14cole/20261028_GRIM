"""A trial, not part of GRIM: the rear edge of a finite plate in VV.  usage (from this folder): grazing.py TREE GHZ

PO's fringe of a rear edge assumes an endless skin in front of it. A wave that runs along a thin plate of finite width with its field across it
hardly notices the plate, so close to its plane the rear edge returns much less. Factor on the fringe across the edge: g*g, with g = 2F-1 for an edge
of 180 degrees (both sides of the plate carry the wave) and F for a thicker one, F Sommerfeld's half plane of the plate's width, for the way in and out.
Said are VV less GHOST's exact 2-D solution, average and share within 3 dB: main, the rule of UPD-212, and the trial. HH stays as it is.
"""
from lib import *
from scipy.special import fresnel
from GRIM_Backend.po.calculation import mesh_estimate as M
src=open('round_sides.py').read(); exec(src[src.index('def plate'):src.index("if __name__")])
ghz=float(sys.argv[2]); ang=np.r_[np.arange(0,10,.5),np.arange(10,60.1,1.)]; low=ang<10
def half(xi):
    """2F-1 of Sommerfeld's half plane, exp(+jwt): 2 exp(j pi/4)/sqrt(pi) * integral from 0 to xi of exp(-j t^2)"""
    s,c=fresnel(xi*math.sqrt(2/math.pi)); return 2*np.exp(1j*math.pi/4)/math.sqrt(math.pi)*math.sqrt(math.pi/2)*(c-1j*s)
ORIGINAL=M._fringe
def with_width(width,k,thin_only=False):
    def fringe(angle,look):
        e,m=ORIGINAL(angle,look); near=np.minimum(look,angle-look); g=half(np.sqrt(2*k*width)*np.sin(np.clip(near,0,np.pi)/2))
        thin=angle>np.radians(330); return e,m*np.where(thin,g**2,(0.5*(1+g))**2 if not thin_only else 1.)
    return fringe
def rounds(wide,thick,front,rear):
    r=thick/2
    def side(steps,s):
        if steps==-1: return np.array([[s*wide/2,0.]])
        return np.array([[s*wide/2,s*r],[s*wide/2,-s*r]]) if steps==0 else arc(s*(wide/2-r),0,r,90 if s>0 else 270,-180,steps)
    return orient(np.r_[side(front,1),side(rear,-1)])
def run(p,wide):
    L=looks2(ang); ex=exact2(p,ghz,ang); t=extruded(p); k=2*np.pi*ghz/WAVE; out=[]
    for name in ('main','rule','trial'):
        M._fringe=with_width(wide*INCH,k) if name=='trial' else ORIGINAL
        try: out.append((name,db(field(t,L,ghz,name!='main')[:,0,:2],2.)-ex))
        finally: M._fringe=ORIGINAL
    return ex,out
if __name__=='__main__':
    print(f'{ghz:g} GHz, average off and share within 3 dB, VV 0-10 | 10-60 deg off the plane (HH the same)')
    for wide,thick in ((6.,.25),(10.,.25),(20.,.25),(6.,.5),(10.,.5),(20.,.5),(10.,1.),(20.,1.)):
        for front,rear in ((12,12),(12,0),(0,0)):
            ex,out=run(rounds(wide,thick,front,rear),wide)
            print(f'{wide:3g} x {thick:4g} in, front {front:2d}, rear {rear:2d}: '+'  ||  '.join(f'{n} {d[low,0].mean():+5.1f} ({np.mean(np.abs(d[low,0])<=3):4.0%}) {d[~low,0].mean():+5.1f} ({np.mean(np.abs(d[~low,0])<=3):4.0%})' for n,d in out)+f'   at 0, 2, 5, 10, 20, 30 deg: '+' '.join(f'{out[2][1][np.argmin(np.abs(ang-a)),0]:+5.1f}' for a in (0,2,5,10,20,30)),flush=True)
