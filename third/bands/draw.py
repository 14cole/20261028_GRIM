"""Build literal GHOST input for concentric coated spheres or two capped spheres."""
from radial import *
def arc(start,stop,n,r=1.):
    theta=np.deg2rad(np.linspace(start,stop,n+1))
    z=np.c_[np.sin(theta),np.cos(theta)]*r
    z[abs(z)<1e-15]=0.
    return z
def drawing(family='band',nodes=8,delta=0.,n=1,facets=1,unit='meters',swap=False,same=False,loss=False,split=False,outer_mu=2.,**unused):
    segments=[]
    def add(t,p,a=0,b=0):
        segments.append((t,a,b,np.array(p)*A/(.0254 if unit=='inches' else 1.)))
    if family=='rank':
        layers=shell(delta,loss,split,outer_mu);mats=[item[1:] for item in layers]
        count=28*facets
        for index,(r,*_) in enumerate(layers,1):
            if r==1.:add(3,arc(0,180,count,r),index)
            else:add(5,arc(0,180,count,r),index+1,index)
        add(4,arc(0,180,count,.6),1)
    else:
        mats=[(1.,1.),(1.,1.)] if family=='band' else [row[1:] for row in shell(delta,loss)]
        north=arc(0,78,14*facets);south=arc(102,180,14*facets)
        add(3,np.vstack((north*1.1,north[-1])),1)
        add(4,north,1)
        add(2,arc(78,102,nodes-1))
        add(3,np.vstack((south[0],south*1.1)),1 if same else 2)
        add(4,south,1 if same else 2)
    def code(a):return len(mats)+1-a if swap and a else a
    s='title: rank and band probes\n'
    for i,(t,a,b,p) in enumerate(segments):
        s+=f'segment: seg{i} {t}\nproperties: {t} {n} 0 {code(a)} {code(b)}\n'
        for q,z in zip(p,p[1:]):s+=' '.join(format(x,'.17g') for x in [*q,*z])+'\n'
    s+='IBCS_Resistances:\nDielectrics:\n'
    for i,(e,m) in enumerate(mats,1):
        s+=f'{code(i)} {e.real:.17g} {e.imag:.17g} {m.real:.17g} {m.imag:.17g}\n'
    return s

DELTAS=(-1.e-8,0.,1.e-8,-.001,.001)
def screens():
    yield dict(family='band',x=CTM,nodes=8,looks=[0.,45.,90.])
    yield dict(family='rank',x=1.2,delta=0.,looks=[0.,45.,90.])
    for k in [2.0,2.74,4.5,1.2]:
        for d in DELTAS:yield dict(family='rank',x=k,delta=d)
    for root,scales in [(CTM,[1.,1.001,1.002,.998,1.004]),(CTE,[1.,1.002,1.004])]:
        for scale in scales:
            for nn in [8,9,6,12,7,10,11]:yield dict(family='band',x=root*scale,nodes=nn)
    for fam in ['part','rank']:
        for d in DELTAS[:3]:yield dict(family=fam,x=2.,delta=d,looks=[0.,45.,90.])
