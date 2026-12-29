"""sect.py TREE SEED0 COUNT KIND: random 2-D sections with fillets against GHOST's exact 2-D solution"""
from shapes17 import *
def fillet(P,R,steps):
    """closed polygon with radius R[i] at corner i, steps[i]; returns points"""
    P=np.asarray(P,float); n=len(P); out=[]
    for i in range(n):
        p,q,r=P[i-1],P[i],P[(i+1)%n]
        if R[i]<=0: out.append(q); continue
        a,b=(p-q)/np.linalg.norm(p-q),(r-q)/np.linalg.norm(r-q); half=math.acos(np.clip(a@b,-1,1))/2
        if abs(half-math.pi/2)<1e-3: out.append(q); continue
        c=q+(a+b)/np.linalg.norm(a+b)*R[i]/math.sin(half); s,e=q+a*R[i]/math.tan(half)-c,q+b*R[i]/math.tan(half)-c
        t=math.atan2(s[1],s[0]); d=math.atan2(s[0]*e[1]-s[1]*e[0],s@e); out+=[c+R[i]*np.array([math.cos(v),math.sin(v)]) for v in t+d*np.linspace(0,1,steps[i]+1)]
    return np.array(out)
def shape(kind,rng):
    u=rng.uniform
    if kind=='L': a,b,t=u(4,10),u(3,8),u(.25,2); return [(0,0),(a,0),(a,t),(t,t),(t,b),(0,b)]
    if kind=='T': a,b,t,s=u(5,12),u(2,6),u(.25,1.5),u(.25,1.5); x=u(.2,.8)*(a-s); return [(0,0),(a,0),(a,t),(x+s,t),(x+s,t+b),(x,t+b),(x,t),(0,t)]
    if kind=='U': a,b,t=u(4,10),u(1,5),u(.25,1.); return [(0,0),(a,0),(a,b),(a-t,b),(a-t,t),(t,t),(t,b),(0,b)]
    if kind=='box': a,b=u(3,12),u(.3,5); return [(0,0),(a,0),(a,b),(0,b)]
    if kind=='trap': a,b,c=u(4,12),u(.3,4),u(.2,2.); return [(0,0),(a,0),(a-c,b),(c*u(-.5,1),b)]
    if kind=='wedge': a,b=u(4,14),u(.4,3); return [(0,0),(a,0),(a*u(.2,.8),b)]
    if kind=='step': a,b,h=u(6,14),u(1,4),u(.05,1.); x=u(.2,.8)*a; return [(0,0),(a,0),(a,b),(x,b),(x,b+h),(0,b+h)]
    if kind=='rib': a,b,h,w=u(6,14),u(1,4),u(.05,1.),u(.1,1.5); x=u(.1,.9)*(a-w); return [(0,0),(a,0),(a,b),(x+w,b),(x+w,b+h),(x,b+h),(x,b),(0,b)]
    if kind=='notch': a,b,h,w=u(6,14),u(1.5,4),u(.05,1.),u(.1,1.5); x=u(.1,.9)*(a-w); return [(0,0),(a,0),(a,b),(x+w,b),(x+w,b-h),(x,b-h),(x,b),(0,b)]
    if kind=='facet': a,b=u(6,14),u(.5,2); return [(0,0),(a*u(.2,.8),-b*u(.2,1)),(a,0),(a*u(.3,.7),b)]
def make(kind,seed):
    rng=np.random.default_rng(seed); P=np.array(shape(kind,rng)); n=len(P); L=np.minimum(np.linalg.norm(P-np.roll(P,1,axis=0),axis=1),np.linalg.norm(P-np.roll(P,-1,axis=0),axis=1))
    mode=rng.integers(3); base=10**rng.uniform(-1.6,-.1); R=np.zeros(n)
    for i in range(n):
        a,b=P[i-1]-P[i],P[(i+1)%n]-P[i]; half=math.acos(np.clip(a@b/np.linalg.norm(a)/np.linalg.norm(b),-1,1))/2; most=.45*L[i]*math.tan(half)
        R[i]=min(most,base if mode==0 else base*rng.choice([0,.5,1,2]) if mode==1 else 10**rng.uniform(-1.6,-.1))
        if R[i]<.01: R[i]=0
    steps=np.full(n,rng.integers(2,13)) if rng.random()<.6 else rng.integers(1,13,n); return P,R,steps
if __name__=='__main__':
    ang=np.arange(0,360,3.); s0,cnt=int(sys.argv[2]),int(sys.argv[3]); kinds=sys.argv[4].split(',') if len(sys.argv)>4 else ['L','T','U','box','trap','wedge','step','rib','notch','facet']
    tot={}; t0=time.time()
    for seed in range(s0,s0+cnt):
        if time.time()-t0>95: print('stopped before seed',seed); break
        kind=kinds[seed%len(kinds)]; P,Rr,st=make(kind,seed); g=float(np.random.default_rng(seed+10**6).choice([1.,1.5,2,3,4,6])); 
        p=orient(fillet(P,Rr,st)); fine=orient(fillet(P,Rr,np.maximum(st,10)))
        try: ex=exact2(fine,g,ang)
        except Exception as e: print(seed,kind,'exact failed',type(e).__name__,str(e)[:80]); continue
        t=extruded(p,2.); B=MeshBody(MeshShape(t),bounces=1); o,w=(db(field(B,looks2(ang),g,r)[:,0,:2],2.) for r in (False,True)); out=[]
        for k,pol in ((1,'HH'),(0,'VV')):
            some=ex[:,k]>ex[:,k].max()-20; do,dn=np.abs(o-ex)[:,k],np.abs(w-ex)[:,k]
            rw,wr=int((some&(do<=3)&(dn>3)).sum()),int((some&(do>3)&(dn<=3)).sum()); a=tot.setdefault((kind,pol),[0,0,0,0.,0.]); a[0]+=rw; a[1]+=wr; a[2]+=int(some.sum()); a[3]+=(do[some]**2).sum(); a[4]+=(dn[some]**2).sum()
            out.append(f'{pol} r>w {rw:3d} w>r {wr:3d} of {int(some.sum()):3d} rms {np.sqrt((do[some]**2).mean()):4.1f}>{np.sqrt((dn[some]**2).mean()):4.1f}')
        flag='  <<<' if any(int(q.split('r>w')[1].split()[0])>int(q.split('w>r')[1].split()[0])+6 for q in out) else ''
        print(f'{seed:4d} {kind:6s} {g:3g} GHz radii/wl '+' '.join(f'{v*g/11.80285:.2f}' for v in Rr)+' st '+' '.join(map(str,st))+' | '+' | '.join(out)+flag,flush=True)
    for (k,p),a in sorted(tot.items()): print(f'   {k:6s} {p}: r>w {a[0]:4d} w>r {a[1]:4d} of {a[2]:5d}, rms {math.sqrt(a[3]/a[2]):.1f} > {math.sqrt(a[4]/a[2]):.1f}')
