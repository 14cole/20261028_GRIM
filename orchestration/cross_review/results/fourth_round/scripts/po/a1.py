from lib import *
import lib
def ellipse(a,b,n): t=np.linspace(0,2*np.pi,n+1); return np.c_[a*np.cos(t),b*np.sin(t)]
def arc(x,y,r,s,tot,n): v=np.radians(s+np.linspace(0,tot,n+1)); return np.c_[x+r*np.cos(v),y+r*np.sin(v)]
def slab(w,t,r,n): # rounded rectangle, w x t
    out=[]
    for sx,sy,s in ((1,1,90),(1,-1,0),(-1,-1,-90),(-1,1,-180)): out.append(arc(sx*(w/2-r),sy*(t/2-r),r,s,-90,n))
    return np.concatenate(out)
ang=np.arange(0,91,1.)
t0=time.time()
for a,b in ((3,.25),(1,.25),(1,.5),(1,.333),(.6,.3)):
    compare2(f'ellipse {2*a:g}x{2*b:g} in, 80 pts',ellipse(a,b,80),(1.5,3,6),ang)
print('stadiums')
for w,t in ((2,.25),(1,.5),(.75,.5),(1.5,1)):
    s=np.unique(slab(w,t,t/2*.9999,8).round(9),axis=0) if 0 else slab(w,t,t/2-1e-4,8)
    compare2(f'bar {w:g}x{t:g} in, half-round ends',s,(1.5,3,6),ang)
print(time.time()-t0)
