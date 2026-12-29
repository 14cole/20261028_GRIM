"""rod.py TREE LENGTH_IN RADIUS_IN STEPS SIDES GHZ...: rod with hemispherical front and square or round rear"""
from my import *
L_,R_,n,s=float(sys.argv[2]),float(sys.argv[3]),int(sys.argv[4]),int(sys.argv[5]); rear=sys.argv[6]; ghz=[float(a) for a in sys.argv[7:]]
asp=np.r_[np.arange(0,31,3.),np.arange(35,181,5.)]
front=[tuple(p) for p in arc(0,-R_,R_,90,-90,n)]
back=[tuple(p) for p in arc(0,-L_+R_,R_,0,-90,n)] if rear=='round' else [(R_,-L_),(0.,-L_)]
line=[(max(a,0.),b) for a,b in front+back]
line[0]=(0.,0.); line[-1]=(0.,-L_)
for g in ghz:
    ex=exact3(line,g,asp); t=turned(line,s)
    o,w=(lev(t,looks3(asp),g,r)[:,0] for r in (False,True))
    print(f'rod {L_} x {2*R_} in dia, {rear} rear, {n} steps {s} sides {g} GHz: radius {R_*g/11.80285:.3f} wl')
    told3('  ',ex,o,w,asp)
    if '-v' in sys.argv: pass
