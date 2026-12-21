"""Regression suites and synthetic checks for research overlays in isolated processes."""
import sys,os,unittest
import compare,candidates
from compare import np,trial
from ghost_backend.compressed import hmatrix as h
from ghost_backend.compressed.coefficients import PairedNativeOracle
from types import SimpleNamespace as NS
from unittest.mock import patch

class Support(unittest.TestCase):
    def test_adjacent_preserves_budget(self):
        for m in (1,2,7,8,9,16,35,65,127,128,255,256,513,1024):
            for n in range(m+1):
                x=candidates.adjacent(m,n)
                self.assertEqual(len(x),n)
                self.assertTrue(np.all(np.diff(x)>0))
                self.assertTrue(np.all((0<=x)&(x<m)))
    def test_fallback(self):
        mesh=object()
        def pair():
            return NS(oracles=[NS(kind='sheet',mesh=mesh,pol=c,combination=None,k0=2.,obs_order=8,src_order=8) for c in ('TE','TM')])
        for i,v in [('mesh',object()), ('kind','dielectric'),('k0',3.),('pol','TM'),('combination',{}),('src_order',7)]:
            p=pair()
            setattr(p.oracles[0],i,v)
            with patch.object(candidates,'old_query',return_value='old') as call:
                self.assertEqual(candidates.share(p,[0],[1]),'old')
                call.assert_called_once()
        for n in [0,1000]:
            with patch.object(candidates,'old_query',return_value='old'):
                self.assertEqual(candidates.share(pair(),range(n),range(n)),'old')
        with patch.object(candidates,'old_query',return_value='old'),patch.object(candidates.op,'mesh_degree',return_value=2):
            self.assertEqual(candidates.share(pair(),[0],[1]),'old')
    def test_exception_cleanup(self):
        for exc in (ValueError,MemoryError,KeyboardInterrupt):
            mesh=object()
            def fail(*args):raise exc
            p=NS(oracles=[NS(kind='sheet',mesh=mesh,n=2,pol=c,combination=None,k0=2.,obs_order=8,src_order=8,geometry=None,
                  query_cache=None,get_with_error=fail) for c in ('TE','TM')])
            with patch.object(candidates.op,'mesh_degree',return_value=1),patch.object(candidates.op,'_assemble_multi'):
                with self.assertRaises(exc):candidates.share(p,[0],[1])
                for x in p.oracles:self.assertIsNone(x.query_cache)

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='unit':
        suite=unittest.defaultTestLoader.loadTestsFromTestCase(Support)
    else:
        candidates.install(mode)
        if mode=='together':
            import radial
            radial.install()
        os.chdir(trial.G)
        suite=unittest.defaultTestLoader.discover('tests')
    outcome=unittest.TextTestRunner().run(suite)
    print('events',candidates.events,flush=True)
    print('counts',outcome.testsRun,len(outcome.failures),len(outcome.errors),len(outcome.skipped),flush=True)
    sys.exit(int(not outcome.wasSuccessful()))
