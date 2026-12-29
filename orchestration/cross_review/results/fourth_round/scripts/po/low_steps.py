"""low_steps.py TREE KIND GHZ ...: a rocket 8 in wide and 48 in long with something small on its skin 30 in behind the tip, bare metal, PO without
bounces less GHOST's exact solution for round bodies, 0 to 30 degrees from the nose. KIND: step (the diameter grows), back (it shrinks), gap (a groove all around).
Each is drawn sharp, with its outer corners rounded, and with all corners rounded (a quarter of the height). Old is the version without the rule for small roundings."""
from lib import *
def corner(p,q,r,R,n=5):
    """the corner q between p and r, rounded with radius R in n steps"""
    p,q,r=(np.asarray(v,float) for v in (p,q,r))
    if not R: return [tuple(q)]
    a,b=(p-q)/np.linalg.norm(p-q),(r-q)/np.linalg.norm(r-q); half=math.acos(np.clip(a@b,-1,1))/2; c=q+(a+b)/np.linalg.norm(a+b)*R/math.sin(half); s,e=q+a*R/math.tan(half)-c,q+b*R/math.tan(half)-c
    t=math.atan2(s[1],s[0]); d=math.atan2(s[0]*e[1]-s[1]*e[0],s@e); return [tuple(c+R*np.array([math.cos(v),math.sin(v)])) for v in t+d*np.linspace(0,1,n+1)]
def line(kind,h,outer,inner):
    at={'step':[(4,-30),(4+h,-30)],'back':[(4,-30),(4-h,-30)],'gap':[(4,-30),(4-h,-30),(4-h,-30-h),(4,-30-h)]}[kind]; last=at[-1][0]
    out={'step':(1,),'back':(0,),'gap':(0,3)}[kind]; whole=[(4,0.)]+at+[(last,-48.)]
    mid=[p for i,q in enumerate(at) for p in corner(whole[i],q,whole[i+2],outer if i in out else inner)]
    return ogive(4,20,40)+mid+[(last,-48),(0,-48)]
kind=sys.argv[2]; asp=np.arange(0,31,2.)
for g in [float(v) for v in sys.argv[3:]]:
    for h in (1/32,1/16,1/8,1/4):
        for name,o,i in (('sharp',0,0),('outer corners rounded',h/4,0),('all rounded',h/4,h/4)):
            l=line(kind,h,o,i); ex=exact3(l,g,asp); body=MeshBody(MeshShape(turned(l,36)),bounces=1); row=[]
            for lab,rule in (('old',False),('new',True)):
                d=db(field(body,looks3(asp),g,rule)[:,0,:2])-ex; row.append(f'{lab} '+', '.join(f'{p} {d[asp<=10,k].mean():+5.1f} {100*np.mean(np.abs(d[asp<=10,k])<=3):3.0f}% | {d[asp>10,k].mean():+5.1f} {100*np.mean(np.abs(d[asp>10,k])<=3):3.0f}%' for p,k in (('HH',1),('VV',0))))
            print(f'{kind} {h:.3f} in = {h*g/11.80285:.3f} wavelengths at {g:g} GHz, {name:21s} exact at 0 deg {ex[0,0]:6.1f}: '+'  ||  '.join(row),flush=True)
