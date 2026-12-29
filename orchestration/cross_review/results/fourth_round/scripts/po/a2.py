from lib import *
def arc(x,y,r,s,tot,n): v=np.radians(s+np.linspace(0,tot,n+1)); return np.c_[x+r*np.cos(v),y+r*np.sin(v)]
def rounded(pts,radii,n):
    """polygon with rounded corners, n steps each (0 radius: sharp)"""
    pts=np.asarray(pts,float); out=[]; m=len(pts)
    for i in range(m):
        p,q,r=pts[i-1],pts[i],pts[(i+1)%m]; R=radii[i]
        if R==0: out.append(q[None]); continue
        a=(p-q)/np.linalg.norm(p-q); b=(r-q)/np.linalg.norm(r-q)
        half=math.acos(np.clip(a@b,-1,1))/2; d=R/math.tan(half); c=q+(a+b)/np.linalg.norm(a+b)*R/math.sin(half)
        s,e=q+a*d-c,q+b*d-c; t0=math.atan2(s[1],s[0]); dt=math.atan2(s[0]*e[1]-s[1]*e[0],s@e)
        k=n if np.isscalar(n) else n[i]
        v=t0+dt*np.linspace(0,1,k+1); out.append(c+R*np.c_[np.cos(v),np.sin(v)])
    return np.concatenate(out)
def naca(c,t,te,n):
    """closed NACA 00xx cut off so that the trailing edge has thickness te (inches), square"""
    x=(1-np.cos(np.linspace(0,np.pi,n+1)))/2; y=5*t*c*(.2969*np.sqrt(x)-.126*x-.3516*x**2+.2843*x**3-.1036*x**4)+te/2*x
    top=np.c_[c*(.5-x),y]; return np.r_[top[::-1],np.c_[c*(.5-x),-y][1:]]
part=sys.argv[2]; ang=np.arange(0,181,1.); t0=time.time()
if part=='naca':
    for c,t,te in ((8,.06,.04),(4,.08,.03),(12,.1,.06)):
        for n in (16,40): compare2(f'NACA {c} in {t:.0%} te {te} n={n}',naca(c,t,te,n),(1.5,3,6,10),ang)
if part=='tail':   # a thick slab whose rear tapers: rounded corner of TURN degrees, radius R
    for turn in (12,18,24,30,45,60):
        for R in (.25,.75):
            h=2.; L=12.; run=1.2/math.tan(math.radians(turn)) if turn>12 else 1.2/math.tan(math.radians(12))
            p=[(-L/2,h-1.2),(-L/2+run,h),(L/2,h),(L/2,-h),(-L/2+run,-h),(-L/2,-h+1.2)]
            compare2(f'taper {turn} deg, radius {R}',rounded(p,[0,R,0,0,R,0],6),(1.5,3,6),ang)
if part=='bumps':
    slab=lambda top: np.r_[top,[(6,0),(6,-2),(-6,-2),(-6,0)]]
    for r in (.25,.5,1.):
        compare2(f'half-round bump r={r}, sharp foot',slab(arc(0,0,r,180,-180,12)),(1.5,3,6),ang)
        f=.3*r; # fillets at the foot
        top=np.r_[arc(-r-f*1.0,f,f,-90,90*.999,5),arc(0,f,r,180,-180,12),arc(r+f,f,f,180,90*.999,5)]
        compare2(f'the same with fillet {f:.3g}',slab(top),(1.5,3,6),ang)
if part=='step':
    for h,R in ((.25,.0625),(.25,.125),(.5,.125),(1,.25)):
        p=[(-6,-2),(-6,0),(0,0),(0,h),(6,h),(6,-2)]
        compare2(f'step {h} in sharp',rounded(p,[0]*6,4),(1.5,3,6),ang)
        compare2(f'step {h} in rounded {R}',rounded(p,[0,0,0,R,0,0],8),(1.5,3,6),ang)
        compare2(f'step {h} in rounded {R}+foot',rounded(p,[0,0,R,R,0,0],8),(1.5,3,6),ang)
print(f'{time.time()-t0:.0f} s')
