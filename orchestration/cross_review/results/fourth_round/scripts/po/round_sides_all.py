"""36 plates with both sides fully rounded, main and the rule of UPD-212, and cut square in main: round_sides_all.py TREE GHZ (from this folder)"""
from lib import *
src=open('round_sides.py').read(); exec(src[src.index('def plate'):src.index("if __name__")])
ghz=float(sys.argv[2]); ang=np.r_[np.arange(0,10,.5),np.arange(10,90.1,1.)]; low,high=ang<10,(ang>=10)&(ang<=60)
def square(wide,thick): return orient(np.array([[-wide/2,-thick/2],[-wide/2,thick/2],[wide/2,thick/2],[wide/2,-thick/2]]))
def say(d,ex,w,k): 
    return f'{np.mean(d[w,k]):+5.1f} ({np.mean(np.abs(d[w,k])<=3):4.0%})'
print(f'{ghz:g} GHz; average off in dB and share within 3 dB, VV 0-10 deg | VV 10-60 | HH 0-10 | HH 10-60')
for wide in (6.,10.,20.):
    for thick in (.25,.5,1.,2.):
        p=plate(wide,thick,12); q=square(wide,thick); L=looks2(ang); ex=exact2(p,ghz,ang); eq=exact2(q,ghz,ang); t=extruded(p); s=extruded(q)
        for name,d in (('main, round',db(field(t,L,ghz,False)[:,0,:2],2.)-ex),('rule, round',db(field(t,L,ghz,True)[:,0,:2],2.)-ex),('main, square',db(field(s,L,ghz,False)[:,0,:2],2.)-eq)):
            print(f'{wide:4g} in wide, {thick:4g} in thick, radius {thick/2*INCH*ghz/WAVE:.3f} wl  {name:12s} '+' | '.join(say(d,ex,w,k) for k in (0,1) for w in (low,high))+f'   exact VV/HH at 0 deg {ex[0,0]:6.1f} {ex[0,1]:6.1f}',flush=True)
