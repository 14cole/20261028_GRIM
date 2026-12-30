from batch import *
import ref
def dense():
    try:
        ref.theta=np.arange(361)*.5
        ref.look=np.array([np.cos(np.deg2rad(ref.theta)),np.sin(np.deg2rad(ref.theta))])
        for n in [160,320]:
            path=here/f'dense_A_3_{n}.npy'
            if not path.exists():np.save(path,calc('A',3,n))
            v=np.load(path)
            print('dense A',n,np.max(abs(v),axis=2),flush=True)
    finally:
        ref.theta=theta
        ref.look=look
    print('dense compare',score(np.load(here/'dense_A_3_160.npy')[0],np.load(here/'dense_A_3_320.npy')[0]),flush=True)
if __name__=='__main__':
    dense()
    for name,f in pairs:
        if not (here/f'{name}_{f:g}_320.npy').exists():run(name,f,320)
        print('refine',name,f,score(load(name,f,160)[0],load(name,f,320)[0]),flush=True)
