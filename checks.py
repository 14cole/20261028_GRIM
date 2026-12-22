"""In-memory tests of checked reductions using the actual operator and conditional fallback."""
import sys,os,unittest
from unittest.mock import patch
from trial57 import h,trial,np
import norm57
sys.path.insert(0,str(trial.G/'tests'))
from test_twod_compression import ArrayOracle,random_matrix

def operator(size=768,remote=False,seed=3):
    xy=np.column_stack((np.arange(size)/size,np.zeros(size)))
    rng=np.random.default_rng(seed)
    m=random_matrix(rng,size,5)@random_matrix(rng,5,size)/size
    m+=np.eye(size,dtype=complex)
    if remote:m[:,size-1]*=9000.
    return h.HMatrixOperator(ArrayOracle(m),xy,leaf=64)

class NormTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        norm57.install(check=True)
    def test_real_and_complex_scaling(self):
        a=operator()
        self.assertTrue(norm57.stats[-1]['used'])
        # Nonuniform dimensionless scaling must reproduce both reductions exactly.
        a.compression_rows=np.geomspace(.0001,21.,a.n)
        a.compression_columns=np.geomspace(890.,.013,a.n)
        a._norms()
        self.assertTrue(norm57.stats[-1]['used'])
    def test_random_trials(self):
        for seed in [0,1,20,170]:
            a=operator(577,seed=seed)
            self.assertTrue(norm57.stats[-1]['used'])
            a.verify_integrity('norm check')
    def test_far_dominance(self):
        a=operator(remote=True)
        self.assertGreater(norm57.stats[-1]['missed'],0)
        self.assertFalse(norm57.stats[-1]['used'])
        self.assertTrue(np.isfinite(a.equilibrate()[2]))
    def test_storage_refusal(self):
        a=operator()
        a.budget=a.ledger.bytes
        a._norms()
        self.assertTrue(norm57.stats[-1]['skipped'])
    def test_no_far(self):
        a=operator(48)
        self.assertTrue(norm57.stats[-1]['skipped'])
    def test_real_rebuild(self):
        a=operator()
        before=a.equilibrate()
        charged=a.bytes
        a.oracle.matrix*=2.
        a.rebuild(a.tolerance)
        self.assertIsNot(before,a.equilibrate())
        np.testing.assert_allclose(a.equilibrate()[0],2*before[0],rtol=2e-13)
        self.assertLessEqual(abs(a.bytes-charged),8192)
    def test_memory_failure(self):
        a=operator()
        with patch.object(h,'_cross_allocation',side_effect=MemoryError):
            with self.assertRaises(MemoryError):a._norms()
        self.assertIsNone(a._sheet_scaling)
    def test_cancel(self):
        a=operator()
        with patch.object(a,'checkpoint',side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):a._norms()
        self.assertIsNone(a._sheet_scaling)
    def test_zero_row(self):
        a=operator()
        a.oracle.matrix[1]=0
        a.rebuild(a.tolerance)
        self.assertTrue(np.isfinite(a.equilibrate()[0]).all())
if __name__=='__main__':unittest.main(verbosity=2)
