"""Splitting every triangle into four: where does the level change, and what does the rule see?"""
from lib import *
src=open('i1.py').read().split("def lev(")[0].split('from lib import *')[1]; exec(src)
def lev(t,l,g,r): return db(field(t,l,g,r)[...,:2])
def edges(t,g):
    b=MeshBody(MeshShape(t),bounces=1); e=b.edges_at([g]); r=b.shape.roundings
    return b,e,r
for name in ('block, 8 steps','swept fin, uneven, 6 steps'):
    t,G=CASES[name]; t=np.asarray(t,float); s=split4(t); ss=split4(s)
    A,B,C,O=(lev(x,L,G,r) for x,r in ((t,True),(s,True),(ss,True),(t,False)))
    some=A>A.max(axis=0)-20; d=np.where(some,np.abs(B-A),0)
    for i,f,p in zip(*np.unravel_index(np.argsort(-d.ravel())[:8],d.shape)):
        print(f'{name} {G[f]} GHz {"VH"[p]*2} az {math.degrees(az[i]):.0f} el {math.degrees(el[i]):.0f}: mesh {A[i,f,p]:.1f}, split {B[i,f,p]:.1f}, split twice {C[i,f,p]:.1f}, old {O[i,f,p]:.1f}, peak {A[:,f,p].max():.1f}')
    for f,g in enumerate(G):
        dd=np.abs(B-A)[:,f]; print(f'  {g} GHz: looks within 20 dB of peak that change by more than 0.5 dB: VV {100*np.mean(dd[some[:,f,0],0]>.5):.0f}% HH {100*np.mean(dd[some[:,f,1],1]>.5):.0f}%, by more than 3 dB: VV {100*np.mean(dd[some[:,f,0],0]>3):.0f}% HH {100*np.mean(dd[some[:,f,1],1]>3):.0f}%')
        for lab,x in (('mesh',t),('split',s),('split twice',ss)):
            b,e,r=edges(x,g); print(f'    {lab:12s} sum of share*length*bend {np.sum(e.share[:,0]*e.length*(e.angle-math.pi)):.5f} m rad, share*length {np.sum(e.share[:,0]*e.length):.4f} m, edges {len(e.length)}')
