"""tiny_fillets.py CHECKOUT rocket|flat LENGTH GHZ OUT.npz: tiny fillets at the rear edges of a long body, from 0.5 to 20 ten-thousandths of its length, in 3 to 24 steps, seen from the nose; less the exact answer"""
import os, sys; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),*"../../cross_review/results/fourth_round/scripts/po".split("/")))
from lib import *
kind=sys.argv[2]; length,ghz=float(sys.argv[3]),float(sys.argv[4]); ang=np.array([0.,1,2,3,5,7,10]); shares=np.array([1.,1.3,1.5,1.7,2,2.5,3,4,6,10,20])*1e-4; steps=(3,6,12,24)
if kind=='rocket':
    body=lambda r,n: ogive(4.,20.,24)+[(4.,20-length+r)]+([tuple(p) for p in arc(4.-r,20-length+r,r,0,-90,n)[1:]] if r else [])+[(0.,20-length)]
    ex=exact3(body(0,0),ghz,ang); level=lambda r,n: db(field(turned(body(r,n),96),looks3(ang,.02),ghz)[:,0,:2])-ex
else:
    def body(r,n):
        p=[(0.,0.),(-12.,2.)]; p+=[tuple(q) for q in arc(-length+r,2-r,r,90,90,n)]+[tuple(q) for q in arc(-length+r,-2+r,r,180,90,n)] if r else [(-length,2.),(-length,-2.)]
        return orient(p+[(-12.,-2.)])
    ex=exact2(body(0,0),ghz,ang); level=lambda r,n: db(field(extruded(body(r,n),2.),looks2(ang),ghz)[:,0,:2],2.)-ex
sharp=level(0,0); all_=np.array([[level(r*length,n) for n in steps] for r in shares]); np.savez(sys.argv[5],ex=ex,sharp=sharp,all=all_,shares=shares,steps=steps,ang=ang)
off=np.abs(all_-sharp).max(axis=2)
print(kind,length,'in',ghz,'GHz: largest difference from the sharp drawn body within 10 degrees of the nose, dB, for',steps,'steps')
for r,row in zip(shares,off): print(f'  fillet {r*1e4:4.1f}e-4 of the length = {r*length:.4f} in | VV '+' '.join(f'{v:5.1f}' for v in row[:,0])+' | HH '+' '.join(f'{v:5.1f}' for v in row[:,1]))
