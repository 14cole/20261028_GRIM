from ref import *
first=[('A',3),('B',1),('B',1.93),('C',2.5),('D',3),('E',3)]
pairs=first+[(name,f) for name,geom in cases.items() for f in geom[-1] if (name,f) not in first]
def load(name,f,n):return np.load(here/f'{name}_{f:g}_{n}.npy')
if __name__=='__main__':
    for name,f in pairs:
        for N in (80,160):
            if not (here/f'{name}_{f:g}_{N}.npy').exists():run(name,f,N)
        print('refine',name,f,score(load(name,f,80)[0],load(name,f,160)[0]),flush=True)
