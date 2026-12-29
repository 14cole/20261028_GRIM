"""A trial, not part of GRIM: VV of long thin wings with the field of a half plane along both skins, instead of PO's 2 on the lit skin and 0 on the other.

usage (from this folder): thin_wave.py TREE GHZ [OUT.pkl], then thin_wave.py TREE table OUT.pkl ...

The current on the skin is that of the incident wave times 2F(+-sqrt(k d)), F Sommerfeld's function of the half plane, d how much longer the way around
the front edge and along the skin is than the direct one, + on the lit skin. The rear edge returns the half plane's fringe times g*g, g the difference
between the two skins there. Said are VV less GHOST's exact 2-D solution for the edge rule of UPD-212 and for the trial: average and share within 3 dB.
"""
from lib import *
src=open('grazing.py').read().replace('ghz=float(sys.argv[2])','ghz=0.'); exec(src[src.index('from scipy.special'):src.index("if __name__=='__main__':")])
U=load(R/'PO_rim/unswept_wing.py')
def F(xi): return 0.5*(1+half(xi))
def finely(p,step):
    q=[p[0]]
    for a,b in zip(p,p[1:]):
        n=max(1,int(np.ceil(np.linalg.norm(b-a)/step))); q+=[a+(b-a)*(i+1)/n for i in range(n)]
    return np.array(q)
def model(p,ghz,ang,rear_thin=True,parts=False):
    """p closed outline in inches, clockwise; front toward +x"""
    k=2*np.pi*ghz/WAVE; q=finely(np.asarray(p,float)*INCH,WAVE/ghz/80); mid=(q[1:]+q[:-1])/2; d=q[1:]-q[:-1]; ds=np.linalg.norm(d,axis=1); n=np.stack([-d[:,1],d[:,0]],1)/ds[:,None]
    if (n*(mid-mid.mean(0))).sum()<0: n=-n
    out=[]
    front=np.argmax(mid[:,0]+1e-6*0); xs=mid[:,0]; tip=xs.max(); at=np.flatnonzero(xs>tip-1e-9); front=at[len(at)//2]        # middle of the front
    rear_=xs.min(); at=np.flatnonzero(xs<rear_+1e-9); back=at[len(at)//2]
    m=len(mid); s=np.cumsum(ds)-ds/2; whole=ds.sum()
    way=(s-s[front])%whole; stop=way[back]; one=way<=stop                                   # along one skin, and the other way around
    arc_=np.where(one,way,whole-way)
    for a in np.radians(ang):
        r=np.array([math.cos(a),math.sin(a)]); ahead=(mid[front]-mid)@r                      # how much later the direct wave arrives
        diff=np.maximum(arc_-ahead,0.); lit=n@r>0
        # a point is seen if no other hides it: for thin convex sections, facing the radar is enough
        xi=np.sqrt(k*diff)*np.where(lit,1.,-1.)
        u=2*F(xi)
        body=-1j*k/(2*np.pi)*np.sum(u/2*(n@r)*np.exp(2j*k*(mid@r))*ds)
        # rear edge: a half plane, with what differs between the two skins there; none in the plane itself
        g=half(math.sqrt(2*k*np.ptp(mid[:,0]))*math.sin(a/2))
        look=np.array([max(a,1e-6)]); e,mm=ORIGINAL(np.array([2*np.pi]),look); optics=-.5*np.tan(look); total=mm+optics
        edge=-(total*g*g-optics*g)[0]*np.exp(2j*k*(mid[back]@r))/(2*np.pi)
        out.append((body,edge))
    out=np.array(out); f=out.sum(1); lev=lambda f:20*np.log10(np.maximum(np.abs(f),1e-9))+10*math.log10(4*math.pi)
    return (lev(f),lev(out[:,0]),lev(out[:,1])) if parts else lev(f)
def table(paths):
    import pickle,re
    rows=[]
    for path in paths:
        ghz,cases=pickle.load(open(path,'rb')); low=ANG<10
        for name,ex,r,d in cases:
            m=re.match(r'airfoil (\S+) in, (\d+)%',name); t=float(m[1])*float(m[2])/100 if m else float(re.search(r'x (\S+) in',name)[1]); rows.append((t*ghz/11.80285,r,d))
    print('thickness in wavelengths, cases | 0-10 deg: rule, trial | 10-60 deg: rule, trial   (share within 3 dB, mean distance)')
    for a,b in ((0,.05),(.05,.1),(.1,.2),(.2,.5),(.5,2)):
        some=[x for x in rows if a<=x[0]<b]; say=lambda k,w:f'{100*np.mean([np.mean(np.abs(x[k][w])<=3) for x in some]):3.0f}% {np.mean([np.abs(x[k][w]).mean() for x in some]):4.1f} dB'
        print(f'{a:4.2f}-{b:4.2f} {len(some):3d} | {say(1,low)}, {say(2,low)} | {say(1,~low)}, {say(2,~low)}')
ANG=np.r_[np.arange(0,10,.5),np.arange(10,60.1,1.)]
if __name__=='__main__' and sys.argv[2]=='table': table(sys.argv[3:]); sys.exit()
if __name__=='__main__':
    ghz=float(sys.argv[2])
    def fin(chord,thick,rear):
        r=thick/2; x0,x1=chord/2,-chord/2; back=[[x1+3*thick,r],[x1,0.],[x1+3*thick,-r]][::-1] if rear=='sharp' else [[x1,-r],[x1,r]]
        return np.r_[arc(x0-r,0,r,90,-180,12),np.array(back)]
    cases=[(f'plate {w:g} x {t:g} in, both round',rounds(w,t,12,12)) for w in (6.,10.,20.) for t in (.25,.5)]+[(f'plate {w:g} x {t:g} in, square',rounds(w,t,0,0)) for w in (6.,10.,20.) for t in (.25,.5)]
    cases+=[(f'airfoil {c:g} in, {100*t:.0f}%',U['airfoil'](c,t)) for c in (12.,16.,30.) for t in (.04,.06,.12)]+[(f'fin 12 x {t:g} in, {b} rear',fin(12,t,b)) for t in (.25,.5) for b in ('sharp','square')]
    print(f'{ghz:g} GHz, VV: average off and share within 3 dB, 0-10 | 10-60 deg off the plane')
    both=[]
    for name,p in cases:
        p=orient(p); ex=exact2(p,ghz,ang)[:,0]; d=model(p,ghz,ang)-ex; r=db(field(extruded(p),looks2(ang),ghz,True)[:,0,:2],2.)[:,0]-ex; both.append((name,ex,r,d))
        print(f'{name:32s} rule {r[low].mean():+5.1f} ({np.mean(np.abs(r[low])<=3):4.0%}) {r[~low].mean():+5.1f} ({np.mean(np.abs(r[~low])<=3):4.0%})  model B {d[low].mean():+5.1f} ({np.mean(np.abs(d[low])<=3):4.0%}) {d[~low].mean():+5.1f} ({np.mean(np.abs(d[~low])<=3):4.0%})  exact at 0 5 10 20 30 45: '+' '.join(f'{ex[np.argmin(np.abs(ang-a))]:5.1f}' for a in (0,5,10,20,30,45))+'  off '+' '.join(f'{d[np.argmin(np.abs(ang-a))]:+5.1f}' for a in (0,5,10,20,30,45)),flush=True)

    import pickle; pickle.dump((ghz,both),open(sys.argv[3],'wb')) if len(sys.argv)>3 else None
