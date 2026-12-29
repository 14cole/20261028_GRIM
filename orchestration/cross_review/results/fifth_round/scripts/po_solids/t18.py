"""t18.py TREE GHZ HEIGHT_MM WIDTH_MM: a rocket (nose + tube) with a conduit along the tube that is one solid with it, less the same shape as one solid (outline right there in both versions)"""
import re
src=open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/t8.py').read().split('for z1,z2,h,w,cen,what in')[0]; exec(src)
from lvl import *
g,h,w=float(sys.argv[2]),float(sys.argv[3])/1e3,float(sys.argv[4])/1e3; az=np.arange(0,181,3.)
a,b=(np.concatenate([p[1] for p in body(.2,1.4,h,w,s)]) for s in (True,False)); o=[rb.find_round_body(MeshShape(x).triangles).outline for x in (a,b)]
print(TREE,f'{g} GHz, rocket 2 m, radius 100 mm, conduit 1.2 m long, {1e3*w:g} mm wide, {1e3*h:g} mm high; largest radius of GHOST: nose + tube {1e3*o[0][:,0].max():.0f}, one solid {1e3*o[1][:,0].max():.0f} mm',flush=True)
f,r=fields(a,g,az),fields(b,g,az); tell('nose + tube with conduit, less one solid',f,r,az)
