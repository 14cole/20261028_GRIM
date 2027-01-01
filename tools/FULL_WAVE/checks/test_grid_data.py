"""Admission and reuse of external material grids on surface and volume paths."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np

from fullwave import solve
from fullwave.grid_data import GridInput, prepare_grids, _stream
from fullwave.spatial import sampler
from .test_volume import CUBE, SIDE


class GridData(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'property.npz'
        self.axes = dict(x_m=np.array([-.2,.2],'>f4'), y_m=[-.2,0.,.2],z_m=[-.2,.2])
        self.spec = dict(grid=self.path.name)
        self.mat = {'m':dict(eps=self.spec)}
        self.opts = dict(volume_cells=6,threads=1)
        self.args = dict(mesh=CUBE,frequencies=[.4,.5],azimuths=[8.],blocks=SIDE,
                         options=self.opts,materials=self.mat,root=self.root,progress=None)

    def test_compressed_tensor(self):
        # Big endian, column major and separate strides for the two properties.
        u = np.asarray([-.2,.2],np.float32)
        t = np.array([[1.6,.03,0.],[.03,1.8-1.j*.02,0.],[0.,0.,1.9]])
        a = np.asfortranarray((1.+u[:,None,None,None,None])*t*np.ones((2,3,2,1,1)),dtype='>c16')
        b = np.array(np.arange(12).reshape(2,3,2)+10,dtype='>u2')
        np.savez_compressed(self.path,**self.axes,eps=a,sheet=b)
        blocks = dict(left=dict(sheet=self.spec),right=dict(sheet=self.spec))
        s,m,cost = prepare_grids(blocks,self.mat,self.root,None)
        self.assertIs(s['left']['sheet']['grid'],s['right']['sheet']['grid'])
        self.assertEqual(blocks['left']['sheet'],self.spec)
        self.assertGreaterEqual(cost,a.nbytes+b.size*16)
        p = np.array([[u[1],.2,.2],[u[0],-.2,-.2]])
        sample = sampler(m['m']['eps'],.5,self.root,'eps')
        np.testing.assert_allclose(sample(p),a[[1,0],[2,0],[1,0]],atol=1.e-14)
        np.testing.assert_array_equal(sampler(s['left']['sheet'],.66,self.root,'sheet')(p)[:,0,0],[21,10])

    def test_preflight_and_cache(self):
        np.savez_compressed(self.path,**self.axes,eps=np.full((2,3,2),1.45,dtype=np.float32))
        with patch('fullwave.grid_data._stream',wraps=_stream) as reads:
            plan = solve(**self.args,plan=True)
            self.assertEqual(reads.call_count,0)
            r = solve(**self.args)
            self.assertEqual(reads.call_count,4)
        plain = solve(**dict(self.args,plan=True,materials={'m':dict(eps=1.45)}))
        for d,other,actual in zip(plan,plain,r.diagnostics):
            self.assertGreater(d['material_grid_bytes'],0)
            # A file-backed law reuses the clipped domain only. A constant
            # may also retain every effective electric and magnetic tensor.
            reuse,constant = d['volume_reuse'],other['volume_reuse']
            self.assertEqual(reuse['mode'],'geometry')
            self.assertEqual(constant['mode'],'contrast')
            self.assertGreater(constant['reserved_bytes'],reuse['reserved_bytes'])
            self.assertEqual(d['estimated_bytes']-reuse['reserved_bytes'],
                             other['estimated_bytes']-constant['reserved_bytes']+d['material_grid_bytes'])
            self.assertEqual(d['material_grid_bytes'],actual['material_grid_bytes'])
            self.assertEqual(d['estimated_bytes'],actual['estimated_bytes'])
        with patch('fullwave.volume_reuse.MAX_BYTES',0):
            uncached = solve(**self.args,plan=True)
            basic = solve(**dict(self.args,plan=True,materials={'m':dict(eps=1.45)}))
            for d,other in zip(uncached,basic):
                self.assertEqual(d['estimated_bytes']-other['estimated_bytes'],d['material_grid_bytes'])
        q = solve(**dict(self.args,materials={'m':dict(eps=float(np.float32(1.45)))}))
        np.testing.assert_allclose(r.field,q.field,atol=1.e-13)

    def test_surface_frequencies_share_a_decoder(self):
        np.savez(self.path,**self.axes,sheet=np.full((2,3,2),83.))
        def run(law):
            return solve(CUBE[:2],[.5,.61],[12.,31.],[35.],root=self.root,
                         blocks={'*':dict(sheet=law)},options=dict(minimum=32,threads=1,align=False),
                         progress=None)
        with patch('fullwave.grid_data._stream',wraps=_stream) as reads:
            r = run(self.spec)
            self.assertEqual(reads.call_count,4)
        np.testing.assert_allclose(r.field,run(83.).field,atol=2.e-12)
        self.assertTrue(all('material_grid_bytes' in d for d in r.diagnostics))

    def test_guard(self):
        a = np.linspace(-1.,1.,150)
        np.savez_compressed(self.path,x_m=a,y_m=a,z_m=a,eps=np.ones((150,)*3,np.int8))
        self.opts['memory_gb'] = .05
        with patch('fullwave.grid_data._stream',side_effect=AssertionError("premature read")):
            with self.assertRaisesRegex(ValueError,"Material grids"):
                solve(**self.args)
        self.opts['memory_gb'] = .5
        self.assertGreater(solve(**self.args,plan=True)[0]['material_grid_bytes'],50_000_000)

    def test_bad_inputs(self):
        for a in [np.full((2,3,2),'s'),np.zeros((3,2,2)),np.array([object()],dtype=object)]:
            np.savez(self.path,**self.axes,eps=a)
            with self.assertRaises(ValueError):
                solve(**self.args,plan=True)
        self.path.write_bytes(b'not an archive')
        with self.assertRaisesRegex(ValueError,'Unreadable material grid'):
            solve(**self.args)
        with ZipFile(self.path,'w') as z:
            data = BytesIO()
            np.save(data,np.array([-.2,.2]))
            z.writestr('x_m.npy',data.getvalue()[:-1])
        with self.assertRaisesRegex(ValueError,'stored array size'):
            solve(**self.args)

    def test_cancel_and_replacement(self):
        a = np.linspace(-1.,1.,3)
        def make(value):
            np.savez(self.path,x_m=a,y_m=a,z_m=a,eps=np.full((3,)*3,value))
        make(1.4)
        grid = GridInput(self.root,self.path.name,'eps',None)
        make(1.5)
        with self.assertRaisesRegex(ValueError,'changed after preflight'):
            grid.evaluator()
        grid = GridInput(self.root,self.path.name,'eps',None)
        def stop():
            nonlocal calls
            calls += 1
            return calls==3
        calls = 0
        grid.cancel = stop
        with self.assertRaises(InterruptedError):
            grid.evaluator()
        self.assertIsNone(grid.interpolate)
