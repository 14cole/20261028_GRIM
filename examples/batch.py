"""Independent jobs for the impedance-backed case, using the same frozen inputs and method."""
from check import *
def one(pair):
    p,l=pair
    v=np.array([fem(pol,p,l,35+8j) for pol in ['HH','VV']])
    np.save(here/f'ibc{l}.npy',v)
    print('FEM ibc',p,l,flush=True)
if __name__=='__main__':
    import multiprocessing
    with multiprocessing.get_context('spawn').Pool(3) as pool:
        work=pool.map_async(one,[(4,2),(5,3),(5,4)])
        for units in ['meters','inches']:np.save(here/f'ibc{units}.npy',run('ibc',units))
        work.get()
