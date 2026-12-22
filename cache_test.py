"""Exercise fresh factors, actual rebuild and cancellation of the scaling pass."""
import sys,os,unittest
from unittest.mock import patch
import run,cached
from run import h,trial,np
sys.path.insert(0,str(trial.G/'tests'))
from test_twod_compression import ArrayOracle,random_matrix
cached.install()

class Scaling(unittest.TestCase):
    def operator(self,seed):
        rng=np.random.default_rng(seed)
        n=512
        t=rng.random(n)
        a=random_matrix(rng,n,6)@random_matrix(rng,6,n)/n+np.diag(3.+t+1j*t)
        src=ArrayOracle(a)
        src.layout={'region_props':{0:dict(k=1.,has_incident=True)},
                    'dof_map':{(j,side):(j*256+idx*128,128) for j in range(2) for idx,side in enumerate(('minus','plus'))},
                    'ifaces':[dict(r_m=0,r_p=1),dict(r_m=1,r_p=2)]}
        with patch.dict(os.environ,GHOST_HMATRIX_EXPERIMENT='weighted'):
            return h.HMatrixOperator(src,np.column_stack([t,.1*np.sin(8*t)+.2*t*t]),leaf=64)
    def test_rebuild(self):
        op=self.operator(11)
        a=op.equilibrate()
        self.assertIs(a,op.equilibrate())
        op.oracle.matrix*=2.
        op.rebuild(op.tolerance*.8)
        self.assertIsNone(op._sheet_scaling)
        b=op.equilibrate()
        self.assertIsNot(a,b)
        self.assertIs(b,op.equilibrate())
        np.testing.assert_allclose(b[0],2*a[0],rtol=1e-11,atol=0.)
        op.verify_integrity('cache-rebuild-test')
    def test_failure(self):
        for exception in (InterruptedError,MemoryError):
            op=self.operator(13)
            with patch.object(op,'_absolute',side_effect=exception):
                with self.assertRaises(exception):op.equilibrate()
            self.assertIsNone(op._sheet_scaling)
            self.assertIs(op.equilibrate(),op.equilibrate())
    def test_independence(self):
        l,r=(self.operator(t) for t in (81,82))
        self.assertFalse(np.shares_memory(l.equilibrate()[0],r.equilibrate()[0]))

if __name__=='__main__':unittest.main()
