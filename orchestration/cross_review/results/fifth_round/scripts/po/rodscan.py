"""does the rule touch rods, probes, small round bodies? prints max |new-old| within 20 dB of peak"""
from my import *
asp=np.r_[np.arange(0,31,2.),np.arange(35,181,5.)]; L=looks3(asp,.13)
def rod(length,r,n,rear):
    front=[tuple(p) for p in arc(0,-r,r,90,-90,n)]
    back=[tuple(p) for p in arc(0,-length+r,r,0,-90,n)] if rear=='round' else [(r,-length),(0.,-length)]
    line=[(max(a,0.),b) for a,b in front+back]; line[0]=(0.,0.); line[-1]=(0.,-length); return line
def split_line(line,most):
    out=[line[0]]
    for a,b in zip(line,line[1:]):
        m=max(1,int(math.ceil(math.dist(a,b)/most))); out+=[(a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m) for i in range(1,m+1)]
    return out
def pitot(r,length,tip): return [(0.,0.),(r,-tip),(r,-length),(0.,-length)]
bodies={}
for s in (6,8,10,12,16,24,48):
    bodies[f'rod r.25 square {s} sides']=(rod(24,.25,6,'square'),s)
    bodies[f'rod r.25 round {s} sides']=(rod(24,.25,6,'round'),s)
    bodies[f'rod r.25 round, rings {s}']=(split_line(rod(24,.25,6,'round'),.25),s)
    bodies[f'pitot cone tip {s}']=(pitot(.25,24,1.5),s)
    bodies[f'pitot, rings {s}']=(split_line(pitot(.25,24,1.5),.3),s)
    bodies[f'sphere r1 {s}']=([(max(a,0.),b) for a,b in arc(0,-1,1,90,-180,max(4,s//2))],s)
    bodies[f'short cyl r.5 l1 {s}']=([(0,0),(.5,0),(.5,-1),(0,-1)],s)
G=[.5,1,2,3,4.5,6,9,12,18]
for name,(line,s) in bodies.items():
    t=turned(line,s); o,n=(lev(t,L,G,r) for r in (False,True)); out=[]
    for f,g in enumerate(G):
        d=np.abs(n-o)[:,f]; some=o[:,f]>o[:,f].max(axis=0)-20
        near=asp<=20
        out.append(f'{g:g}:{max(d[some[:,p],p].max() for p in (0,1)):.1f}/{d[near].max():.1f}')
    print(f'{name:28s} {len(t):6d} tri  within 20 dB / nose<=20 deg: '+' '.join(out),flush=True)
