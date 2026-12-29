"""t23.py TREE GHZ feet | ring | compare [NAMES]: a rocket of one solid with four fins on curved feet of 85 degrees (a bolted fin can); reference: the full ring with the fins as solids of their own, which v265 solves right (gaps of 5 degrees closed); saved per tree"""
import re
src=open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/t21.py').read().split('for cover,cnt in')[0]; exec(src.replace('want=sys.argv[2:]','want=[]'))
from lvl import *
g=float(sys.argv[2]); az=np.arange(0,181,3.); what=sys.argv[3]
if what=='feet': T=np.concatenate([p[1] for p in O]+[footed(R,.005,.05,.3,85,10+90*i,.12) for i in range(4)])
if what=='ring': T=np.concatenate([p[1] for p in O]+[rev(tube(R,R+.005,.05,.3),44,2)]+[prism([(R+.002,.05),(R+.125,.05),(R+.125,.3),(R+.002,.3)],-.003,.003,10+90*i) for i in range(4)])
if what!='compare':
    b=rb.find_round_body(MeshShape(T).triangles); print(TREE,what,'radius of GHOST',(1e3*b.outline[:,0].max()).round(1),'mm, taken out',len(getattr(b,'drawn',())),'of',len(T),flush=True); np.savez(f't23_{TREE}_{what}_{g:g}.npz',f=fields(T,g,az))
else:
    r=np.load(f't23_{TREE}_ring_{g:g}.npz')['f']; names=sys.argv[4:] or [TREE]
    for t in names: tell(f'{t}: four fins on feet of 85 deg',np.load(f't23_{t}_feet_{g:g}.npz')['f'],r,az)
    i=[0,3,7,10,15,20,30,40]; print('az',row(az[i])); [print(k,row(db(x)[i,p])) for p in (0,1) for k,x in (('ring',r),*((t,np.load(f't23_{t}_feet_{g:g}.npz')['f']) for t in names))]
