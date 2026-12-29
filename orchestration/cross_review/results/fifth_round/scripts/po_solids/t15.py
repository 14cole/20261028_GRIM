"""t15.py TREE GHZ GAP_MM THICK_MM LENGTH: a sleeve with a gap to the body, held by nothing in the mesh; exact: the same with a thin web that joins them, hidden in the gap"""
from lvl import *
g,gap,t,ln=float(sys.argv[2]),float(sys.argv[3])/1e3,float(sys.argv[4])/1e3,float(sys.argv[5]); L,R=1.6,.1; H=1.2; nose=ogive(L,R,.4); one=[*nose,(R,0),(0,0)]; lo=.3; hi=lo+ln; az=np.arange(0,181,1.)
T=np.concatenate([rev(one,40,3),rev(tube(R+gap,R+gap+t,lo,hi),36,0)]); m=(lo+hi)/2; w=.002
true=[*nose,(R,m+w),(R+gap,m+w),(R+gap,hi),(R+gap+t,hi),(R+gap+t,lo),(R+gap,lo),(R+gap,m-w),(R,m-w),(R,0),(0,0)]; full=[*nose,(R,hi),(R+gap+t,hi),(R+gap+t,lo),(R,lo),(R,0),(0,0)]
e=exact(true,g,az); f2=exact(full,g,az); bare=exact(one,g,az); print(TREE,f'{g} GHz, body {L} m, radius {1e3*R:.0f} mm; sleeve {ln} m long, {1e3*t:g} mm thick, gap {1e3*gap:g} mm = {100*gap/L:.2f}% of the length',flush=True)
tell('(sleeve filled up, less exact)',f2,e,az); tell('(body without sleeve, less exact)',bare,e,az)
try: b=rb.find_round_body(MeshShape(T).triangles); print('   GHOST radius',1e3*b.outline[:,0].max().round(4),'drawn',len(getattr(b,'drawn',())),'of',len(T)); f=fields(T,g,az); tell('told',f,e,az)
except Exception as x: print('   ',type(x).__name__,str(x)[:120])
try: tell('PO alone',fields(T,g,az,round_=False),e,az)
except Exception as x: print(x)
