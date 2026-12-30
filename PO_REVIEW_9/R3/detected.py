"""Use the two extracted outlines in isolation at each frequency."""
from smooth import *
if __name__=='__main__':
    f,outline=map(int,sys.argv[1:])
    with np.load(HERE/'outline.npz') as u:
        np.testing.assert_allclose(u['axis'],u['nose'],atol=1e-12)
        np.testing.assert_allclose(u['foot'],[0,0,0],atol=1e-12)
        line=u[f'line{outline}'][::-1]
        np.testing.assert_allclose(line[[0,-1]],[[0.,0.],[0.,2.4384]],atol=1e-12)
    data=solve(line,f,12)
    np.savez_compressed(HERE/f'detected_{f}_{outline}.npz',GHz=f,outline=outline,**data)
