"""Unit checks focused on the research overlays. A new process owns all bindings."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace as NS
import run
from run import trial, h, np
from ghost_backend.twod.formulations import sheet
from ghost_backend.twod.assembly import kernels
from ghost_backend.twod.assembly.session import AssemblySession,_SESSION
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.compressed import factor
import scoped, layers
stock=trial.sweep.solve,h._paired_densities,h._fit_scales,HMatrixFactor.relative_errors
scoped.install()

class Tests(unittest.TestCase):
    def test_scope(self):
        self.assertIs(stock[1],h._paired_densities)
        for mode in ('weighted','both','contact','standard'):
            for edges in [((0,1),(1,2)),((0,1),(0,2)),((0,1),(1,-1)),((0,1),)]:
                layout=dict(ifaces=[dict(r_p=a,r_m=b) for a,b in edges])
                t=NS(tree=NS(experiment=mode),oracle=NS(layout=layout))
                self.assertEqual(layers.nested(t), mode=='weighted' and edges[-1]==(1,2))
    def test_weighted_peak_and_zero_safety(self):
        for v in (np.zeros(3),np.array([1.,1e-14,0.])):
            t=NS(n=3,compression_rows=np.ones(3),compression_columns=np.ones(3),
                 tree=NS(weighted=True,experiment='weighted'),
                 oracle=NS(layout={'ifaces':[dict(r_m=0,r_p=1),dict(r_m=1,r_p=2)]}),
                 near=[NS(start=0,stop=3,columns=np.arange(3),u=np.diag(v))],checkpoint=lambda:None)
            a,b=stock[2](t)
            x,y=h._fit_scales(t)
            np.testing.assert_array_equal(y,b)
            np.testing.assert_allclose(x,a**1.5,rtol=2e-15)
            self.assertTrue(np.isfinite(x).all())
    def test_lazy_projection(self):
        session=AssemblySession()
        session.plane_wave_loads['monostatic']=True
        session.pending=('item',NS(evidence={'shared_query_targets':2}))
        mesh=object()
        angles=np.arange(9.)
        val=(np.arange(90).reshape(10,9)-7j).astype(complex)
        for indices in ([],[0,9],[1,2,6,9]):
            pins=np.array(indices,int)
            with _SESSION.override(session),patch.object(kernels,'incident_loads',return_value=(None,val.copy())):
                b=sheet.rhs_many(mesh,2.,angles,'TE',pins)
                self.assertTrue(np.all(b[pins]==0))
                self.assertIsNone(kernels._cached_loads(object(),2.,kernels.directions(angles),None))
                self.assertIsNone(kernels._cached_loads(mesh,2.,kernels.directions(angles+.5),None))
                self.assertIsNone(kernels._cached_loads(mesh,3.,kernels.directions(angles),None))
                for _ in range(2):
                    y=kernels._cached_loads(mesh,2.,kernels.directions(angles),None)['dn']
                    np.testing.assert_array_equal(y,val)
                    self.assertFalse(np.shares_memory(y,b))
                    y[:]=7.
                    self.assertTrue(np.all(b[pins]==0))
    def test_relative_residual_boundaries(self):
        rng=np.random.default_rng(981)
        f=object.__new__(HMatrixFactor)
        f.a=NS(oracle=NS(kind='sheet'),evidence=dict(shared_query_targets=2),row_error=np.ones(101)*1e-14)
        for n in (1,31,32,33,64,105,181,256):
            x,b,r=(rng.normal(size=(101,n))+1j*rng.normal(size=(101,n)) for _ in range(3))
            b[:,0]=0
            np.testing.assert_allclose(stock[3](f,x,b,r),f.relative_errors(x,b,r),atol=0,rtol=1e-15)
    def test_cancelled_fit(self):
        def stop():raise InterruptedError()
        t=NS(n=1,compression_rows=np.ones(1),compression_columns=np.ones(1),
            tree=NS(weighted=True,experiment='weighted'),checkpoint=stop,
            oracle=NS(layout={'ifaces':[dict(r_m=0,r_p=1),dict(r_m=1,r_p=2)]}),
            near=[NS(start=0,stop=1,columns=np.array([0]),u=np.ones((1,1)))])
        with self.assertRaises(InterruptedError):h._fit_scales(t)
    def test_failed_allocation(self):
        with patch.object(h.np,'zeros',side_effect=MemoryError):
            t=NS(n=1,near=[],checkpoint=lambda:None,compression_rows=np.ones(1),compression_columns=np.ones(1),
                tree=NS(weighted=True,experiment='weighted'),oracle=NS(layout={
                'ifaces':[dict(r_m=0,r_p=1),dict(r_m=1,r_p=2)]}))
            with self.assertRaises(MemoryError):h._fit_scales(t)

if __name__=='__main__':unittest.main()
