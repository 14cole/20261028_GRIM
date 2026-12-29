"""longrim.py TREE LENGTH RADIUS_BODY GHZ: rocket with a very small fillet on its rear rim: strips of the fillet narrower than 1e-4 of the length"""
from shapes17 import *
Lz,Rb,g=float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4]); asp=np.array([0,.25,.5,1,1.5,2,3,5,8,12.]); sides=int(sys.argv[5]) if len(sys.argv)>5 else 48
def body(r,n): return ogive(Rb,4*Rb,24)+[(Rb,-Lz+r)]+([tuple(p) for p in arc(Rb-r,-Lz+r,r,0,-90,n)[1:]] if r else [])+[(0.,-Lz)]
sharp=ogive(Rb,4*Rb,24)+[(Rb,-Lz),(0.,-Lz)]
ex=exact3(sharp,g,asp); print(f'rocket {Lz} long, {2*Rb} wide, {g} GHz. aspect      ',row(asp)); 
for k,p in ((1,'HH'),(0,'VV')): print('exact, sharp rim            ',p,'                 ',row(ex[:,k]))
L=looks3(asp,.02); t=turned(sharp,sides); o,w=(lev(t,L,g,r)[:,0] for r in (False,True)); 
for k,p in ((1,'HH'),(0,'VV')): print('PO sharp drawn, less exact  ',p,'            old  ',drow((o-ex)[:,k])); print('                                            new  ',drow((w-ex)[:,k]))
for r in (.04,.0625,.09,.125):
    e2=exact3(body(r,12),g,asp) if r>.1 else ex
    for n in (4,8,12,16,24):
        t=turned(body(r,n),sides); o,w=(lev(t,L,g,q)[:,0] for q in (False,True)); wide=r*math.pi/2/n
        for k,p in ((1,'HH'),(0,'VV')): print(f'fillet {r:6.4f} = {r*g/11.80285:.4f} wl {n:2d} steps, strips {wide/(1e-4*Lz):4.2f} of the limit {p} old  ',drow((o-e2)[:,k])); print(f'                                                               new  ',drow((w-e2)[:,k]),flush=True)
