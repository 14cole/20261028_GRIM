"""Where are the edges of the uneven swept fin, and which count?"""
from lib import *
src=open('i1.py').read().split("def lev(")[0].split('from lib import *')[1]; exec(src)
t,G=CASES['swept fin, uneven, 6 steps']; t=np.asarray(t,float)
for lab,x in (('mesh',t),('split',split4(t))):
    sh=MeshShape(x); b=MeshBody(sh,bounces=1); r=sh.roundings; j,alone=JOINED(r,np.array([WAVE/3]))
    print(lab,'triangles',len(sh.triangles),'sharp bends',r.sharp.sum(),'single',r.single.sum(),'ends',r.ends.sum())
    al=alone[sh.edge_bends][:,0]; mid=sh.edges.mean(1)/INCH; ln=np.linalg.norm(sh.edges[:,1]-sh.edges[:,0],axis=1)/INCH; ang=np.degrees(sh.edge_angle)-180
    for lo,hi in ((0,20),(20,29.9),(29.9,31),(31,60),(60,80),(80,120),(120,181)):
        w=(ang>=lo)&(ang<hi)
        if w.any(): print(f'  drawn edges with a bend of {lo}-{hi}: length {ln[w].sum():.1f} in, that counts {np.sum(al[w]*ln[w]):.1f} in; x from {mid[w,0].min():.1f} to {mid[w,0].max():.1f}, y {mid[w,1].min():.1f} to {mid[w,1].max():.1f}')
    m=j.middle/INCH; w=j.share[:,0]*j.length/INCH; a=np.degrees(j.angle)-180
    # position relative to the front edge line x = 12-7 v... front at root 12, tip 5+... 
    v=m[:,1]/14; front=12-7*v; rear=12-7*v-(12+v*(5-12)); d=(front-m[:,0])/(front-rear)
    for lo,hi in ((-1,.05),(.05,.95),(.95,2)):
        q=(d>=lo)&(d<hi); print(f'  joined edges at {lo}..{hi} of the chord: {q.sum()} length*share {w[q].sum():.1f} in, mean bend {np.sum(w[q]*a[q])/max(w[q].sum(),1e-9):.0f} deg')
        if q.any(): h=np.histogram(a[q],np.arange(0,181,20),weights=w[q])[0]; print('      length*share by bend 0..180 in steps of 20:',h.round(1))
