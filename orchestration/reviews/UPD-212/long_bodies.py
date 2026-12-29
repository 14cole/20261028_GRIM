"""long_bodies.py CHECKOUT GHZ: tiny fillets at the rear edges of bodies 400 in long, 1/32 to 1/8 in in 3 to 24 steps, a rocket and a flat body: largest difference within 10 degrees of the nose from the same body with those edges drawn sharp, without and with the rule. PO without bounces."""
import os, sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),*"../../cross_review/results/fourth_round/scripts/po".split("/")))
from lib import *
ghz=float(sys.argv[2]); length=400.; ang=np.array([0.,1,2,3,5,7,10])
rocket=lambda r,n: ogive(10.,50.,24)+[(10.,50-length+r)]+([tuple(p) for p in arc(10.-r,50-length+r,r,0,-90,n)[1:]] if r else [])+[(0.,50-length)]
def flat(r,n):
    p=[(0.,0.),(-30.,5.)]; p+=[tuple(q) for q in arc(-length+r,5-r,r,90,90,n)]+[tuple(q) for q in arc(-length+r,-5+r,r,180,90,n)] if r else [(-length,5.),(-length,-5.)]
    return orient(p+[(-30.,-5.)])
make={'rocket':(lambda r,n: turned(rocket(r,n),120),looks3(ang,.02),1.),'flat':(lambda r,n: extruded(flat(r,n),2.),looks2(ang),2.)}
for kind,(mesh,looks,span) in make.items():
    level=lambda r,n,q=True: db(field(mesh(r,n),looks,ghz,q)[:,0,:2],span); sharp=level(0,0)
    for r in (1/32,1/16,1/8):
        rows=[[np.abs(level(r,n,q)-sharp).max(axis=0) for n in (3,6,12,24)] for q in (False,True)]
        print(f'{kind} 400 in, {ghz} GHz, fillet {r:.4f} in = {r/length*1e4:.1f}e-4 of the length: '+' | '.join(name+' VV '+' '.join(f'{v[0]:5.1f}' for v in row)+' HH '+' '.join(f'{v[1]:5.1f}' for v in row) for name,row in zip(('before','rule'),rows)),flush=True)
