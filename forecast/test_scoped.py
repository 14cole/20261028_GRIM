"""Run in an isolated export at the pinned PR head. Preserve all test expectations."""
import unittest,sys
from pathlib import Path
sys.path[:0]=[str(Path.cwd()),str(Path.cwd()/'tests')]
from scoped import fr,price,old
from ghost_backend.twod.samples import compact_samples
from contextlib import nullcontext
class Scope(unittest.TestCase):
    def test_scope(self):
        cases=0
        for form in [None,'single_dielectric','multi_region','combined','single_pec']:
            for kind in ('dense','tiled','hierarchical'):
                for count in [1,2,7,360,361,1024]:
                    for compact in (True,False):
                        m={} if form is None else {'formulation':form}
                        plan=dict(selected='dense' if kind=='dense' else 'compressed',meshes=[{},m],candidates={'compressed':dict(hmatrix=kind=='hierarchical')})
                        with compact_samples() if compact else nullcontext():
                            self.assertEqual(price(count,plan)-old(count,plan),8192 if (form=='multi_region' and kind=='hierarchical') else 0)
                        cases+=1
        self.assertEqual(cases,180)
if __name__=='__main__':
    fr._result_estimate=price
    suite=unittest.defaultTestLoader.discover('tests')
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Scope))
    result=unittest.TextTestRunner().run(suite)
    sys.exit(int(not result.wasSuccessful()))
