"""extent.py TREE: a fin with a very small rounding, alone and together with a small far body that makes the mesh large: field of both less that of the far body, against the fin alone"""
from flat import *
P=np.array([(0,0),(-6,0),(-7,5),(-4,5)],float); az=np.arange(-90,91,3.); L=np.r_[around(az,0.5),around(az,15)]; G=[1.5,3,6.,10]
for thick in (.02,.03,.06,.12):
    for n in (3,6,12,24):
        t=slab(P,thick/2,n,None,inner=False,corner_deg=45); base=field(t,L,G,True)[...,:2]; oldb=field(t,L,G,False)[...,:2]; out=[]
        fine=field(slab(P,thick/2,16,None,inner=False,corner_deg=10),L,G,True)[...,:2]
        for far in (0,30,60,120,240):
            tet=np.array([[(0,0,0),(0,1,0),(1,0,0)],[(0,0,0),(1,0,0),(0,0,1)],[(0,0,0),(0,0,1),(0,1,0)],[(1,0,0),(0,1,0),(0,0,1)]],float)*.05*INCH+np.array([-3*INCH,far*INCH,0]); 
            f=(field(np.r_[t,tet],L,G,True)-field(tet,L,G,True))[...,:2] if far else base
            s=[]
            for k in (1,0):
                d=np.abs(db(f[...,k])-db(fine[...,k])); some=db(fine[...,k])>db(fine[...,k]).max(axis=0)-20; s.append('/'.join(f'{d[some[:,g],g].max():.1f}' for g in range(len(G))))
            out.append(f'{far}: HH {s[0]} VV {s[1]}')
        print(f'thick {thick} {n:2d} steps; largest dB off the fine fin (within 20 dB) at 1.5/3/6/10 GHz; far body at '+' | '.join(out),flush=True)
