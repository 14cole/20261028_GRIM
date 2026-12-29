"""A long fin with a half-round front in N steps: the same skin in triangles as wide as a facet, and each of them split into four."""
from lib import *
src=open('i1.py').read(); exec(src[src.index('def split4'):src.index('def rz')])
def fin_section(chord,thick,facets,rear=2.):
    h,x,a=thick/2,chord/2,np.radians(np.linspace(90,-90,facets+1))
    front=np.stack([x-h+h*np.cos(a),h*np.sin(a)],1); return np.concatenate([[[-x,0.],[-x+rear*thick,h]],front,[[-x+rear*thick,-h],[-x,0.]]])
ang=np.r_[np.arange(0,181,1.)]; L=looks2(ang); near=ang<=60; rear=ang>=120
for thick in (.25,.5):
    for g in (1.5,3,6):
        ex=exact2(orient(fin_section(12,thick,24)),g,ang)
        for n in (3,4,5,6,12):
            t=extruded(orient(fin_section(12,thick,n))); s=split4(t)
            row=[]
            for lab,x,r in (('old',t,False),('new',t,True),('new, split',s,True)):
                v=db(field(x,L,g,r)[:,0,:2],2.); 
                if lab=='new': a=v
                if lab=='new, split': b=v
                row.append(f'{lab}: '+' '.join(f'{(v-ex)[w,k].mean():+5.1f} {100*np.mean(np.abs(v-ex)[w,k]<=3):3.0f}%' for w in (near,) for k in (1,0)))
            some=ex>ex.max(axis=0)-20; d=np.abs(a-b)
            print(f'{thick} in {g} GHz {n:2d} steps, 0-60 deg, HH VV less exact | '+' | '.join(row)+f' | split changes by up to HH {d[:,1][some[:,1]].max():.1f} VV {d[:,0][some[:,0]].max():.1f} dB',flush=True)
