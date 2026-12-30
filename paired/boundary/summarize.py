"""Read stored reference fields; do not call GHOST."""
from batch import *
def report():
    for n,m in [(80,160),(160,320)]:
        errors=[]
        counts=np.zeros((2,),int)
        for name,f in pairs:
            if not (here/f'{name}_{f:g}_{m}.npy').exists():continue
            lo=load(name,f,n)
            hi=load(name,f,m)
            errors.append(np.array([score(a,b) for a,b in zip(lo,hi)]))
            counts+=np.sum((abs(lo[0]/hi[0]-1)<.005)&(abs(20*np.log10(abs(lo[0]/hi[0])))<.1),1)
        if errors:print(n,m,'count',len(errors),'resolved samples',counts,'max errors rows filled, air, intact | HH then VV | complex % of peak, absolute dB, relative complex',np.max(errors,axis=0))
    for name,f in [('B',1.),('D',3.)]:
        direct=[]
        for q in [8,11]:
            a,b=np.load(here/f'air_{name}_{f:g}_{q}.npy')
            direct.append(b-a)
        print('open-slot direct refinement',name,score(*direct))
        for n in [160,320]:
            if (here/f'{name}_{f:g}_{n}.npy').exists():
                print('aperture vs open direct',name,n,score(load(name,f,n)[1],direct[1]))
    if (here/'dense_A_3_320.npy').exists():
        lo=np.load(here/'dense_A_3_160.npy')
        hi=np.load(here/'dense_A_3_320.npy')
        print('dense means 0.5 degree. A 3 GHz',score(lo[0],hi[0]))
        print('dense vs 5 degrees',score(hi[0,:,::10],load('A',3,320)[0]))
        levels=20*np.log10(abs(hi[0])/np.max(abs(hi[0]),axis=1)[:,None])
        print('dense min dB',levels.min(1),'location',np.argmin(levels,axis=1)*.5)
    for name,f in first:
        n=320 if (here/f'{name}_{f:g}_320.npy').exists() else 160
        a,b,p=load(name,f,n)
        d=lambda x:20*np.log10(np.max(abs(x),1)/np.max(abs(p),1))
        print(name,f,'filled less plain depth',d(a),'filled less air depth',d(a-b))
if __name__=='__main__':report()
